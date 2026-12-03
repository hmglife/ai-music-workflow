#!/usr/bin/env python3
"""Fixed-command gate for ai-music-workflow.

WHY THIS EXISTS
---------------
A clean install has no user data home, no config, no distilled profile and no Excel template.
Letting the skill "do work" in that state produces generic, wrongly formatted documents, and the
onboarding docs used to contradict themselves ("put your documents in inbox/" before inbox/ existed).
So the workflow now has THREE fixed commands, in dependency order:

    init      create the user data home + config (idempotent, never destructive)
    distill   turn any imported material into <DATA_HOME>/profile.md
    template  produce at least one usable .xlsx template

The Chinese utterances the designer actually says are kept in COMMANDS / GUIDANCE below;
the CLI subcommands and the `command` values used in this file are the English names.

Everything else the skill can produce (requirement doc, prompts, feedback doc, asset archiving)
is BLOCKED until all three prerequisites exist. The gate is a script, not a paragraph in a doc,
so it cannot be skipped by accident.

USAGE
-----
    python workflow.py init                     # run the init command
    python workflow.py status [--json]          # what is ready / what is missing
    python workflow.py gate --for work [--json] # must be called before any producing task
    python workflow.py gate --for distill|template|init
    python workflow.py route --text "<what the user said>" [--attachment] [--paths P ...] [--json]

`route` maps any way of handing over material (a pasted path, an attachment, a file reference,
free-form speech) onto one of the fixed commands, using the CURRENT state as the tie-breaker.
Semantic judgement still belongs to the agent; this script is the deterministic backstop.
The `command`, `required_command` and `guidance` fields contain the Chinese utterances to
relay to the designer; the CLI subcommands remain init / distill / template.

State is derived from REAL FILES, never from a "completed" flag: a config that claims a step is
done but whose profile/template is gone is treated as not done and forces that step again.
Material handed over live in the conversation (attachment, path, pasted text, spoken habits)
also counts; archive it into `inbox/` first, or let the agent treat it as supplied when
gating distill.

Standard library only. Never writes into the skill folder.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import profile_store as store  # noqa: E402  (same directory, resolved at runtime)

COMMANDS = ("初始化", "开始蒸馏", "生成模板")
CONFIG_NAME = "workflow.json"
CONFIG_SCHEMA = 1
MATERIAL_SUFFIXES = (".docx", ".doc", ".xlsx", ".xlsm", ".xls", ".txt", ".md", ".pdf", ".zip")
TEMPLATE_SUFFIXES = (".xlsx", ".xlsm")
WORK_TASKS = ("work", "requirement", "prompt", "feedback", "assets")

GUIDANCE = {
    "初始化": "我还没建好你的工作目录。先说「初始化」，我会生成配置目录（画像、源文档、模板都集中在一个文件夹），不会动你已有的文件。",
    "开始蒸馏": "目录已就绪，但还没有你的画像。把过往需求文档发我、给路径、直接贴内容，或口述你的写法习惯都行，然后说「开始蒸馏」。",
    "生成模板": "画像已就绪，还缺一份 Excel 模板。给我一份你写过的真实需求单并说「生成模板」；没有现成文档也可以让我生成一份标准骨架。",
}

INTENT_PATTERNS = {
    "init": (r"初始化", r"\binit\b", r"配置目录", r"刚装|刚安装|新装|第一次用|首次使用",
             r"\bset\s*up\b", r"建(好)?目录"),
    "import": (r"接过来", r"导入", r"迁移", r"旧数据", r"换机器", r"\bimport\b", r"备份\s*zip"),
    "distill": (r"蒸馏", r"学习我的风格", r"更新画像", r"重新学习", r"\bdistill", r"提炼.*风格"),
    "template": (r"生成模板", r"做(一份|个)?模板", r"造模板", r"当我的模板", r"做成我的.{0,8}模板",
                 r"\btemplate\b", r"模板"),
    "work": (r"需求文档", r"需求单", r"写需求", r"整理成\s*Excel", r"提示词", r"\bprompt",
             r"反馈文档", r"修改意见", r"帮我写反馈", r"素材归档", r"做成音乐", r"转成\s*Suno|Lyria"),
}

MATERIAL_PATTERN = re.compile(
    r"(?:[A-Za-z]:[\\/]|~[\\/]|\.{1,2}[\\/])[^\s\"'<>|]+|@[\w.\-]+|"
    r"\.(?:docx?|xlsx?|xlsm|xls|txt|md|pdf|zip)\b", re.I)

# A past/handed-over document is an INPUT, even when its name contains words like 需求文档.
# Only an explicit "make me something" verb turns the same sentence into a producing request.
MATERIAL_CUES = (r"这些|这份|那些|以前|过往|旧|历史|给你|发给|发你|上传|附件|路径|"
                 r"接过来|放进|导入|@|参考文档|源文档")
PRODUCE_CUES = (r"帮我|给我|我想|想要|需要|请|写一份|生成|整理|转成|做成|出一份|开始写")


def config_path() -> Path:
    return Path(store.paths()["home"]) / CONFIG_NAME


def read_config():
    p = config_path()
    if not p.is_file():
        return None
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def _usable_files(folder: str, suffixes, recursive=False):
    d = Path(store.paths()[folder])
    if not d.is_dir():
        return []
    it = d.rglob("*") if recursive else d.iterdir()
    return sorted(f.name for f in it
                  if f.is_file() and f.suffix.lower() in suffixes
                  and not f.name.startswith("~$") and ".bak" not in f.name
                  and not f.name.startswith("."))


def state() -> dict:
    p = store.paths()
    home = Path(p["home"])
    manifest = store.read_manifest()
    cfg = read_config()
    initialized = bool(
        home.is_dir()
        and all(Path(p[k]).is_dir() for k in ("inbox", "templates", "feedback"))
        and isinstance(manifest, dict)
        and manifest.get("schema_version") == store.SCHEMA_VERSION
        and isinstance(cfg, dict)
        and cfg.get("schema_version") == CONFIG_SCHEMA
        and set(COMMANDS).issubset(set(cfg.get("commands", [])))
    )
    profile_file = Path(p["profile"])
    profile = profile_file.is_file() and profile_file.stat().st_size > 0
    templates = _usable_files("templates", TEMPLATE_SUFFIXES)
    materials = _usable_files("inbox", MATERIAL_SUFFIXES, recursive=True)

    if not initialized:
        required = "初始化"
    elif not profile:
        required = "开始蒸馏"
    elif not templates:
        required = "生成模板"
    else:
        required = None

    return {
        "data_home": str(home),
        "initialized": initialized,
        "config_valid": isinstance(cfg, dict) and cfg.get("schema_version") == CONFIG_SCHEMA,
        "manifest_valid": isinstance(manifest, dict)
                          and manifest.get("schema_version") == store.SCHEMA_VERSION,
        "profile": profile,
        "templates": templates,
        "materials": materials,
        "required_command": required,
        "ready_for_work": required is None,
        "commands": list(COMMANDS),
    }


def guidance_for(required, need_materials=False) -> str:
    if required == "开始蒸馏" and need_materials:
        return (GUIDANCE["开始蒸馏"] + " 目前 `inbox/` 里还没有可用文档；对话里直接给材料或口述习惯也算。")
    return GUIDANCE.get(required, "前置都齐了，可以开工。")


def gate(task: str) -> dict:
    s = state()
    required = s["required_command"]
    need_materials = bool(task == "distill" and not s["materials"])
    if task == "init":
        allowed = True
        effective = "初始化"
    elif task == "distill":
        allowed = s["initialized"]
        effective = "开始蒸馏" if allowed else required
    elif task == "template":
        allowed = s["initialized"] and s["profile"]
        effective = "生成模板" if allowed else required
    else:
        allowed = s["ready_for_work"]
        effective = required
    return {
        "task": task,
        "allowed": allowed,
        "required_command": None if allowed else required,
        "command": effective,
        "need_materials": need_materials and allowed,
        "guidance": "前置都齐了，可以开工。" if allowed and not need_materials
                    else ("开始蒸馏需要材料：把过往需求文档发我、给路径、直接贴内容，或口述写法习惯（会生成标注来源的基础画像）。"
                          if need_materials else guidance_for(required)),
        "state": {k: s[k] for k in ("initialized", "profile", "templates",
                                    "materials", "ready_for_work")},
    }


def detect_intent(text: str, attachment: bool, paths) -> tuple[str, bool]:
    blob = " ".join([text or "", *(paths or [])])
    has_material = bool(attachment or MATERIAL_PATTERN.search(blob))
    produce = bool(re.search(PRODUCE_CUES, blob))
    material_cue = bool(attachment or re.search(MATERIAL_CUES, blob))
    # An explicit fixed command wins over material inference, even when a file is attached:
    # "初始化" with an old-data zip must route to init + import, not to a generic handover.
    for intent in ("init", "import", "distill", "template"):
        if any(re.search(pat, blob, re.I) for pat in INTENT_PATTERNS[intent]):
            return intent, has_material
    if has_material and material_cue and not produce:
        return "material", True
    if attachment and not produce:
        return "material", True
    if any(re.search(pat, blob, re.I) for pat in INTENT_PATTERNS["work"]):
        return "work", has_material
    return ("material" if has_material else "unknown"), has_material


def route(text: str, attachment: bool, paths) -> dict:
    s = state()
    intent, has_material = detect_intent(text, attachment, paths)
    required = s["required_command"]
    guidance_override = None

    if intent == "init":
        command, why = "初始化", "用户明确要求初始化。"
        if s["initialized"]:
            guidance_override = ("已经初始化过：这条指令可以重复执行，只会刷新配置，"
                                 "不会动画像、模板或源文档。")
    elif intent == "import":
        command = "初始化" if not s["initialized"] else required or "work"
        why = "导入旧数据 / 整包迁移：先确保目录与配置存在，再按缺口继续。"
    elif intent == "distill":
        command = "开始蒸馏" if s["initialized"] else required
        why = "用户明确要求蒸馏；缺前置时先补前置。"
    elif intent == "template":
        command = "生成模板" if (s["initialized"] and s["profile"]) else required
        why = "用户明确要求生成模板；缺前置时先补前置。"
    elif intent == "work":
        command = required or "work"
        why = "产出类请求：先过闸门，缺什么就引导哪条固定指令。"
    elif intent == "material":
        excel_source = any(str(p).lower().endswith((".xlsx", ".xlsm", ".xls")) for p in (paths or []))
        if not s["initialized"]:
            command, why = "初始化", "收到材料但还没有配置目录，先初始化再接收。"
        elif not s["profile"]:
            command, why = "开始蒸馏", "收到材料且尚无画像，判断为蒸馏输入。"
        elif not s["templates"] and (excel_source or "模板" in (text or "")):
            command, why = "生成模板", "已有画像、缺模板，且给的是表格类文档，判断为模板来源。"
        else:
            command, why = required or "work", "材料可作为本次工作的参考素材。"
    else:
        command, why = required or "work", "未识别到明确指令，按当前缺口引导。"

    if guidance_override is None and command in COMMANDS:
        if command == "开始蒸馏" and s["profile"]:
            guidance_override = "已有画像：重新蒸馏会先自动备份旧画像，再按新材料更新。"
        elif command == "生成模板" and s["templates"]:
            guidance_override = (f"已有 {len(s['templates'])} 份模板：这次按你给的文档再生成一份，"
                                 "不影响现有模板。")

    blocked_by = [] if command in ("work",) or command == "初始化" else None
    if blocked_by is None:
        blocked_by = [c for c in COMMANDS
                      if (c == "初始化" and not s["initialized"])
                      or (c == "开始蒸馏" and not s["profile"])
                      or (c == "生成模板" and not s["templates"])]
        blocked_by = blocked_by[:1] if command in blocked_by else []

    return {
        "intent": intent,
        "has_material": has_material,
        "command": command,
        "blocked_by": blocked_by,
        "why": why,
        "guidance": guidance_override or guidance_for(command if command in COMMANDS else required),
        "state": {k: s[k] for k in ("initialized", "profile", "templates",
                                    "materials", "required_command")},
    }


def cmd_init(_args) -> int:
    rc = subprocess.run([sys.executable, str(HERE / "profile_store.py"), "init"],
                        check=False).returncode
    if rc != 0:
        print("[error] 初始化失败：profile_store.py init 未能完成。", file=sys.stderr)
        return rc
    cfg = read_config() or {}
    cfg.update({
        "schema_version": CONFIG_SCHEMA,
        "skill_version": store.skill_version(),
        "commands": list(COMMANDS),
        "updated": datetime.now().isoformat(timespec="seconds"),
        "note": "Fixed-command workflow state. Readiness is derived from real files, not this file.",
    })
    p = config_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[ok] 初始化完成：{store.paths()['home']}")
    print(f"     配置：{p.name}（三条固定指令：{' / '.join(COMMANDS)}）")
    for line in _human(state()).splitlines():
        print("     " + line)
    return 0


def _human(s: dict) -> str:
    def mark(ok):
        return "已就绪" if ok else "未就绪"
    lines = [
        f"初始化 {mark(s['initialized'])} · 画像 {mark(s['profile'])} · "
        f"模板 {mark(bool(s['templates']))}",
        f"模板 {len(s['templates'])} 份 · inbox 材料 {len(s['materials'])} 份",
    ]
    lines.append("下一步：" + (s["required_command"] or "可以开工（写需求单 / 提示词 / 反馈 / 素材归档）"))
    return "\n".join(lines)


def _emit(obj, as_json: bool, human: str = ""):
    if as_json:
        print(json.dumps(obj, ensure_ascii=False, indent=2))
    else:
        print(human or json.dumps(obj, ensure_ascii=False, indent=2))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="run 初始化 (idempotent)")
    p_status = sub.add_parser("status", help="report prerequisites")
    p_status.add_argument("--json", action="store_true")
    p_gate = sub.add_parser("gate", help="check whether a task may start")
    p_gate.add_argument("--for", dest="task", required=True,
                        choices=("init", "distill", "template", *WORK_TASKS))
    p_gate.add_argument("--json", action="store_true")
    p_route = sub.add_parser("route", help="map user input onto a fixed command")
    p_route.add_argument("--text", default="")
    p_route.add_argument("--attachment", action="store_true")
    p_route.add_argument("--paths", nargs="*", default=[])
    p_route.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.cmd == "init":
        return cmd_init(args)
    if args.cmd == "status":
        s = state()
        _emit(s, args.json, _human(s))
        return 0
    if args.cmd == "gate":
        g = gate(args.task)
        _emit(g, args.json, f"[{'允许' if g['allowed'] else '拦截'}] {g['guidance']}")
        return 0 if g["allowed"] else 1
    r = route(args.text, args.attachment, args.paths)
    _emit(r, args.json, f"识别：{r['intent']} → 指令「{r['command']}」｜{r['why']}\n{r['guidance']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
