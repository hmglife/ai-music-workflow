#!/usr/bin/env python3
"""Manage the designer's USER DATA HOME so a skill upgrade never touches personal data.

THE PROBLEM this solves
-----------------------
A skill folder gets replaced on every update or clean install. Anything a designer owns —
the distilled profile, past requirement documents, their own Excel templates, tuning notes —
must therefore live OUTSIDE it, in ONE folder that can be backed up or handed over as a unit.

    <user_home>/Documents/ai-music-workflow/          (the user data home)
      ├── profile.md          distilled profile (+ profile.bak-* automatic backups)
      ├── inbox/              past requirement documents used for distillation
      ├── templates/          the designer's own Excel templates
      ├── feedback/           AI-prompt tuning notes
      ├── adapters/           adapters the designer added for other AI tools (optional)
      ├── deliveries/         generated deliveries, one folder per project (configurable)
      ├── workflow.json       fixed-command and delivery-root settings
      ├── data_home.json      schema/version marker (small, machine-read)
      └── README.md           what this folder is, how to back it up / import it

The skill folder contains **zero personal data**. Set AI_MUSIC_WORKFLOW_HOME to relocate the
whole folder (e.g. to a non-synced drive). Legacy locations are still READ as a fallback so an
older install keeps working; `migrate` copies them into the new home without deleting anything.

VERSION ADAPTATION
------------------
`check` verifies BOTH the data-home structure (schema_version) and the profile's
`_Skill version: X.Y.Z_` marker against the running SKILL.md version. A version bump does NOT
re-distil anything: follow references/distillation.md's adaptation table, then `stamp`.

USAGE
-----
    python profile_store.py init        # create the data home + README (idempotent)
    python profile_store.py paths       # print every path the skill uses
    python profile_store.py status      # human-readable state
    python profile_store.py check       # health + version check (0 = current, 1 = act, 2/3 = stop)
    python profile_store.py migrate     # copy legacy data into the data home (never deletes)
    python profile_store.py import --from <folder|zip|profile.md>
    python profile_store.py export --to <backup.zip>
    python profile_store.py backup      # timestamped copy of the profile
    python profile_store.py stamp       # mark the profile as adapted to this version
    python profile_store.py path        # print the active profile path only
    python profile_store.py version     # print the running Skill version

Nothing is ever deleted without an explicit flag; every overwrite is backed up first.
Standard library only.
"""
import os
import re
import sys
import json
import shutil
import zipfile
import argparse
import tempfile
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

SKILL_NAME = "ai-music-workflow"
PROFILE_NAME = "profile.md"
MANIFEST_NAME = "data_home.json"
CONFIG_NAME = "workflow.json"
README_NAME = "README.md"
SUBDIRS = ("inbox", "templates", "feedback")
SCHEMA_VERSION = 2

# A profile's version marker, e.g. "_Skill version: 2.0.0_" near the top of the file.
VERSION_LINE = "_Skill version: {version}_"
# [ \t] instead of \s: with re.M, \s* would swallow the following blank line on a refresh.
VERSION_RE = re.compile(r"^_?Skill version:[ \t]*\*?\*?(\d+\.\d+\.\d+)\*?\*?_?[ \t]*$",
                        re.M | re.I)

DATA_HOME_README = """# ai-music-workflow · 用户数据目录

这个文件夹存放**你自己的东西**，与 Skill 安装目录完全分开。升级、重装、删除 Skill 都不会动这里。

| 内容 | 用途 |
|---|---|
| `profile.md` | 从你过往需求文档蒸馏出的个人画像（语气、审美、字段习惯）。**最不可重建**，优先备份 |
| `profile.bak-*.md` | 每次改写/盖章前的自动备份 |
| `inbox/` | 蒸馏用的旧需求文档（Word / Excel / txt / Markdown） |
| `templates/` | 你自己的 Excel 需求模板（带团队字体与行高） |
| `feedback/` | AI 音乐提示词的调优笔记 |
| `adapters/` | 你自己加的 AI 音乐工具适配文件（可选） |
| `deliveries/` | 生成的需求单 / 反馈单，按项目分文件夹，例如 `deliveries/GameX/`（位置可改） |
| `workflow.json` | 固定指令与交付目录设置 |
| `data_home.json` | 结构版本标记，供 Skill 升级时检查 |

## 备份 / 换机器
把**整个文件夹**复制走即可；也可以让工作流执行 `scripts/profile_store.py export --to <xxx.zip>`。
新机器上把文件夹（或 zip）路径告诉工作流，它会用 `import --from` 一次接过来，不用重新蒸馏。

## 注意
- 如果这里位于 OneDrive / 网盘同步目录，`inbox/` 里的真实需求文档会被自动上传。敏感项目请设
  `AI_MUSIC_WORKFLOW_HOME` 指向一个不同步的位置。
- 交付给音乐公司的需求单和素材默认放在本目录的 `deliveries/<项目>/` 下。换目录时让工作流执行
  `workflow.py set-delivery-root <新路径>`，已有的案子会一起移过去。
- 这个文件夹可以整包交给同事，但请先自行检查是否含不便外传的项目资料。
"""


# ----------------------------------------------------------------------------- paths

def skill_dir():
    """The skill folder = parent of this script's directory (scripts/ lives inside it)."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def data_home():
    """The ONE user-owned folder. Resolution only — this never creates anything."""
    override = os.environ.get("AI_MUSIC_WORKFLOW_HOME", "").strip()
    if override:
        return os.path.abspath(os.path.expanduser(override))
    home = os.path.expanduser("~")
    docs = os.path.join(home, "Documents")
    if os.path.isdir(docs):
        return os.path.join(docs, SKILL_NAME)
    # Hosts without a Documents folder (some Linux/containers) fall back to a hidden home dir.
    return os.path.join(home, "." + SKILL_NAME)


def legacy_home():
    """Pre-2.0.0 durable home, kept as a READ fallback and a migration source."""
    return os.path.join(os.path.expanduser("~"), ".workbuddy", SKILL_NAME)


def legacy_skill_data():
    """Pre-2.0.0 in-skill data folder, kept as a READ fallback and a migration source."""
    return os.path.join(skill_dir(), "data")


def _sub(name):
    return os.path.join(data_home(), name)


def paths():
    return {
        "home": data_home(),
        "profile": os.path.join(data_home(), PROFILE_NAME),
        "inbox": _sub("inbox"),
        "templates": _sub("templates"),
        "feedback": _sub("feedback"),
        "adapters": _sub("adapters"),
        "deliveries": _delivery_root(),
        "config": os.path.join(data_home(), CONFIG_NAME),
        "manifest": os.path.join(data_home(), MANIFEST_NAME),
    }


def _delivery_root():
    """Resolved by delivery_root.py so every script agrees on one location."""
    from pathlib import Path
    import delivery_root
    return str(delivery_root.resolve(Path(data_home())))


def resolve_profile():
    """New home wins; both legacy locations are still readable so old installs keep working."""
    for p in (paths()["profile"],
              os.path.join(legacy_home(), PROFILE_NAME),
              os.path.join(legacy_skill_data(), PROFILE_NAME)):
        if os.path.isfile(p):
            return p
    return None


def skill_version():
    """The running Skill's version, from SKILL.md frontmatter (single source of truth)."""
    path = os.path.join(skill_dir(), "SKILL.md")
    try:
        with open(path, "r", encoding="utf-8") as f:
            head = f.read(4000)
    except OSError:
        return None
    m = re.match(r"^---\s*\n(.*?)\n---", head, re.S)
    if not m:
        return None
    v = re.search(r'^version:\s*"?([^"\n]+)"?\s*$', m.group(1), re.M)
    return v.group(1).strip() if v else None


def read_manifest():
    p = paths()["manifest"]
    if not os.path.isfile(p):
        return None
    try:
        with open(p, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def profile_version(path):
    """The Skill version the profile was last adapted to; None for older, unmarked profiles."""
    if not path or not os.path.isfile(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            text = f.read(4000)
    except OSError:
        return None
    m = VERSION_RE.search(text)
    return m.group(1) if m else None


def stamp_text(text, version):
    """Insert or refresh the version marker without touching any profile content."""
    line = VERSION_LINE.format(version=version)
    if VERSION_RE.search(text):
        return VERSION_RE.sub(line, text, count=1)
    lines = text.splitlines()
    idx = next((i for i, l in enumerate(lines)
                if l.strip().startswith("_Distilled on") or l.strip().startswith("_Confirmed")),
               None)
    if idx is None:
        idx = 0 if lines and lines[0].startswith("#") else -1
    while idx + 1 < len(lines) and lines[idx + 1].strip().startswith("_"):
        idx += 1
    lines.insert(idx + 1, line)
    return "\n".join(lines) + "\n"


# ----------------------------------------------------------------------------- helpers

def _stamp():
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def _backup(path):
    """Copy `path` next to itself with a timestamp. Returns the backup path, or None."""
    if not os.path.isfile(path):
        return None
    base, ext = os.path.splitext(path)
    dst = f"{base}.bak-{_stamp()}{ext}"
    shutil.copy2(path, dst)
    return dst


def _describe(path):
    if not path or not os.path.isfile(path):
        return "缺失 / absent"
    size = os.path.getsize(path)
    when = datetime.fromtimestamp(os.path.getmtime(path)).strftime("%Y-%m-%d %H:%M")
    return f"{size} B · 修改于 {when}"


def _skip(name):
    """Skill-owned scaffolding that must never be mistaken for user data."""
    return name.startswith(".") or name in (README_NAME, MANIFEST_NAME, "__pycache__")


def _copy_user_files(src_dir, dst_dir, exts=None):
    """Recursively COPY user files (never move/delete). Returns list of relative paths."""
    copied = []
    if not os.path.isdir(src_dir):
        return copied
    for root, dirs, files in os.walk(src_dir):
        dirs[:] = [d for d in dirs if not _skip(d)]
        for name in sorted(files):
            if _skip(name):
                continue
            if exts and not name.lower().endswith(exts):
                continue
            src = os.path.join(root, name)
            rel = os.path.relpath(src, src_dir)
            dst = os.path.join(dst_dir, rel)
            if os.path.isfile(dst) and os.path.getsize(dst) == os.path.getsize(src):
                continue  # already migrated, don't duplicate
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
            copied.append(rel.replace("\\", "/"))
    return copied


def legacy_has_user_files():
    """True when user data still needs migrating into the data home.

    The old durable home is allowed to keep its files as a safety backup — once the profile exists
    in the new home, those copies are no longer "residue". The skill folder, however, must be
    completely clean: ANY personal file there is residue.
    """
    sd = legacy_skill_data()
    if os.path.isfile(os.path.join(sd, PROFILE_NAME)):
        return True
    for sub in SUBDIRS:
        d = os.path.join(sd, sub)
        if not os.path.isdir(d):
            continue
        for root, dirs, files in os.walk(d):
            dirs[:] = [x for x in dirs if not _skip(x)]
            for f in files:
                if _skip(f):
                    continue
                if sub == "templates" and not f.lower().endswith((".xlsx", ".xlsm", ".xls")):
                    continue
                return True
    if (os.path.isfile(os.path.join(legacy_home(), PROFILE_NAME))
            and not os.path.isfile(paths()["profile"])):
        return True
    return False


def _install_profile(src, why):
    """Copy a profile into the data home, backing up whatever is already there."""
    if not os.path.isfile(src):
        print(f"[error] 找不到画像文件: {src}")
        return 2
    dst = paths()["profile"]
    os.makedirs(data_home(), exist_ok=True)
    if os.path.abspath(src) == os.path.abspath(dst):
        print(f"[ok] 已经在数据根，无需处理: {dst}")
        return 0
    b = _backup(dst)
    if b:
        print(f"[backup] 原有画像已备份 → {b}")
    shutil.copy2(src, dst)
    print(f"[ok] {why}")
    print(f"      来源: {src}")
    print(f"      现在: {dst}")
    return 0


# ----------------------------------------------------------------------------- commands

def cmd_init(_args):
    """Create the data home structure and its manifest/README. Idempotent, never destructive."""
    p = paths()
    os.makedirs(p["home"], exist_ok=True)
    for name in SUBDIRS:
        os.makedirs(p[name], exist_ok=True)
    m = read_manifest() or {}
    m.update({"schema_version": SCHEMA_VERSION,
              "skill_version": skill_version(),
              "updated": datetime.now().isoformat(timespec="seconds"),
              "note": "User data home for ai-music-workflow. Safe to back up as one folder."})
    with open(p["manifest"], "w", encoding="utf-8", newline="\n") as f:
        json.dump(m, f, ensure_ascii=False, indent=2)
        f.write("\n")
    if not os.path.isfile(os.path.join(p["home"], README_NAME)):
        with open(os.path.join(p["home"], README_NAME), "w", encoding="utf-8", newline="\n") as f:
            f.write(DATA_HOME_README)
    print(f"[ok] 用户数据根就绪 (schema {SCHEMA_VERSION}): {p['home']}")
    for name in SUBDIRS:
        print(f"     {name}/")
    return 0


def cmd_paths(_args):
    for key, val in paths().items():
        print(f"{key:10s} {val}")
    return 0


def cmd_status(_args):
    p = paths()
    m = read_manifest()
    active = resolve_profile()
    print("用户数据根 / User data home")
    print(f"  位置: {p['home']}  ({'存在' if os.path.isdir(p['home']) else '缺失'})")
    print(f"  结构版本: {m.get('schema_version', '未初始化') if m else '未初始化'} "
          f"(当前 {SCHEMA_VERSION})")
    print(f"  画像: {active or '（无）'}")
    if active:
        print(f"      {_describe(active)}")
        print(f"      适配版本: {profile_version(active) or '未标记'}")
    print(f"  Skill 版本: {skill_version() or '读取失败'}")
    print("  旧位置 (只读回退 / 迁移来源):")
    print(f"      {legacy_home()}")
    print(f"      {legacy_skill_data()}")
    backups = []
    if os.path.isdir(p["home"]):
        backups = [f for f in sorted(os.listdir(p["home"]))
                   if f.startswith("profile") and ".bak" in f]
    if backups:
        print(f"  画像备份 {len(backups)} 份: {', '.join(backups[-3:])}")
    return 0


def cmd_check(_args):
    """One health check for BOTH the data home and the profile version."""
    p = paths()
    sv = skill_version()
    m = read_manifest()
    active = resolve_profile()
    pv = profile_version(active)
    root_ok = os.path.isdir(p["home"]) and m is not None and m.get("schema_version") == SCHEMA_VERSION
    legacy_residue = legacy_has_user_files()
    in_new_home = bool(active and os.path.abspath(active) == os.path.abspath(p["profile"]))

    print("数据根与画像检查 / Data home & profile check")
    print(f"  Skill 版本:   {sv or '读取失败'}")
    print(f"  数据根:       {p['home']}")
    print(f"  结构版本:     {m.get('schema_version', '未初始化') if m else '未初始化'} "
          f"(需要 {SCHEMA_VERSION})")
    print(f"  画像路径:     {active or '（无）'}")
    print(f"  画像适配版本: {pv or '未标记（旧版蒸馏）'}")
    print(f"  旧位置残留:   {'有' if legacy_residue else '无'}")

    if not active:
        print("  → 状态: NO_PROFILE（按画像门控走首次蒸馏 / 导入）")
        return 2
    if not sv:
        print("  → 状态: UNKNOWN（版本读取失败，不要自动改写画像）")
        return 3
    if not root_ok or not in_new_home or legacy_residue:
        print("  → 状态: NEEDS_MIGRATE（先跑 init + migrate，把数据搬进统一数据根）")
        print("     migrate 只复制、不删除；旧位置会保留，确认无误后可自行清理。")
        return 1
    if pv != sv:
        print(f"  → 状态: OUTDATED（需要按适配表增量适配到 {sv}）")
        print("     逐行应用适配表：从画像标记的下一个版本起直到当前版本；未标记旧画像从第一行起。")
        print("     后面版本写着「内容不动」也不能跳过前面版本要求的修订。")
        print("     只改每行列出的章节；先 backup，全部改完再 stamp。")
        print("     绝不重新蒸馏、不改动语气 / 审美 / 字段集 / 已确认决策。")
        return 1
    print("  → 状态: CURRENT（结构、画像版本都正常，直接加载画像）")
    return 0


def cmd_migrate(_args):
    """COPY all legacy user data into the new data home. Never moves or deletes anything."""
    p = paths()
    os.makedirs(p["home"], exist_ok=True)
    report = []
    # 1. profile + backups from the old durable home
    lh = legacy_home()
    if os.path.isdir(lh):
        for name in sorted(os.listdir(lh)):
            if name == PROFILE_NAME or (name.startswith("profile") and ".bak" in name and name.endswith(".md")):
                src = os.path.join(lh, name)
                dst = os.path.join(p["home"], name)
                if os.path.isfile(dst) and os.path.getsize(dst) == os.path.getsize(src):
                    continue
                if name == PROFILE_NAME and os.path.isfile(dst):
                    b = _backup(dst)
                    if b:
                        print(f"[backup] 数据根原有画像已备份 → {b}")
                shutil.copy2(src, dst)
                report.append(f"profile/{name}")
    # 2. old in-skill data/ (inbox, templates, feedback, legacy profile)
    sd = legacy_skill_data()
    if os.path.isdir(sd):
        lp = os.path.join(sd, PROFILE_NAME)
        if os.path.isfile(lp) and not os.path.isfile(p["profile"]):
            shutil.copy2(lp, p["profile"])
            report.append("profile/profile.md (legacy in-skill)")
        for sub in SUBDIRS:
            exts = (".xlsx", ".xlsm", ".xls") if sub == "templates" else None
            for rel in _copy_user_files(os.path.join(sd, sub), p[sub], exts=exts):
                report.append(f"{sub}/{rel}")
    cmd_init(None)
    print(f"[ok] 迁移完成，共复制 {len(report)} 项（旧文件全部保留未动）:")
    for r in report:
        print(f"     · {r}")
    if not report:
        print("     （没有发现需要迁移的旧数据）")
    return 0


def _find_in_dir(root, depth=4):
    """Find a profile inside a folder the user pointed at (new home, old skill, backup …)."""
    for cand in (os.path.join(root, PROFILE_NAME),
                 os.path.join(root, "data", PROFILE_NAME),
                 os.path.join(root, SKILL_NAME, "data", PROFILE_NAME)):
        if os.path.isfile(cand):
            return cand
    hits = []
    root_depth = root.rstrip(os.sep).count(os.sep)
    for cur, dirs, files in os.walk(root):
        if cur.count(os.sep) - root_depth >= depth:
            dirs[:] = []
            continue
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for f in files:
            if f == PROFILE_NAME or (f.startswith("profile") and ".bak" in f and f.endswith(".md")):
                hits.append(os.path.join(cur, f))
    if not hits:
        return None
    hits.sort(key=lambda p: (os.path.basename(p) != PROFILE_NAME, -os.path.getmtime(p)))
    return hits[0]


def _import_folder(root, report):
    """Import a whole user data home (or an old skill folder) into the current one."""
    p = paths()
    os.makedirs(p["home"], exist_ok=True)
    imported_profile = False
    root_profile = os.path.join(root, PROFILE_NAME)
    if os.path.isfile(root_profile):
        rc = _install_profile(root_profile, "已导入画像")
        if rc:
            return rc
        report.append(PROFILE_NAME)
        imported_profile = True
    # timestamped backups sitting next to the profile
    for name in sorted(os.listdir(root)):
        src = os.path.join(root, name)
        if (os.path.isfile(src) and name.startswith("profile")
                and ".bak" in name and name.endswith(".md")):
            dst = os.path.join(p["home"], name)
            if not os.path.isfile(dst):
                shutil.copy2(src, dst)
                report.append(name)
    # subdirectories: new home layout, or old skill's data/<sub> layout
    for sub in SUBDIRS:
        for base in (os.path.join(root, sub), os.path.join(root, "data", sub)):
            if not os.path.isdir(base):
                continue
            exts = (".xlsx", ".xlsm", ".xls") if sub == "templates" else None
            for rel in _copy_user_files(base, p[sub], exts=exts):
                report.append(f"{sub}/{rel}")
    # designer-made adapters
    for rel in _copy_user_files(os.path.join(root, "adapters"), p["adapters"], exts=(".md",)):
        report.append(f"adapters/{rel}")
    # delivery settings from an old workflow.json, then the delivery folders themselves
    _import_config(root, report)
    old_deliveries = os.path.join(root, "deliveries")
    if os.path.isdir(old_deliveries):
        from pathlib import Path
        import delivery_root
        res = delivery_root.import_deliveries(Path(data_home()), Path(old_deliveries))
        report.extend(f"deliveries/{os.path.basename(x)}" for x in res.get("copied", []))
        for c in res.get("conflicts", []):
            print(f"[warn] 同名交付文件夹内容不同，未覆盖: {c['target']}")
    # legacy profile at <root>/data/profile.md, or nested in an old skill backup
    if not imported_profile:
        found = _find_in_dir(root)
        if found and os.path.basename(found) == PROFILE_NAME:
            rc = _install_profile(found, "已导入旧技能里的画像")
            if rc:
                return rc
            report.append("profile.md (legacy)")
    return 0


def _import_config(root, report):
    """Carry over delivery-root settings. Fixed-command state is rebuilt by init."""
    src = os.path.join(root, CONFIG_NAME)
    if not os.path.isfile(src):
        return
    try:
        with open(src, "r", encoding="utf-8") as f:
            old = json.load(f)
    except (OSError, ValueError):
        return
    if not isinstance(old, dict):
        return
    keys = ("delivery_root", "delivery_root_source", "delivery_root_prompted",
            "delivery_categories")
    carried = {k: old[k] for k in keys if k in old}
    if not carried:
        return
    # An absolute root from another machine that does not exist here falls back to the
    # default, so imported deliveries land inside this data home instead of a dead path.
    root_val = str(carried.get("delivery_root", ""))
    if os.path.isabs(os.path.expanduser(root_val)) and not os.path.isdir(os.path.expanduser(root_val)):
        carried["delivery_root"] = "deliveries/"
        print(f"[note] 原交付目录在这台机器上不存在，改用默认位置: {root_val}")
    dst = os.path.join(data_home(), CONFIG_NAME)
    cur = {}
    if os.path.isfile(dst):
        try:
            with open(dst, "r", encoding="utf-8") as f:
                cur = json.load(f) or {}
        except (OSError, ValueError):
            cur = {}
    cur.update(carried)
    cur["delivery_root_source"] = "imported"
    cur["delivery_root_prompted"] = True
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        json.dump(cur, f, ensure_ascii=False, indent=2)
        f.write("\n")
    report.append(f"{CONFIG_NAME} (delivery settings)")


def cmd_import(args):
    """Import a whole data home / old skill folder / zip / a bare profile.md."""
    src = os.path.expanduser(args.source.strip().strip('"').strip("'"))
    if not os.path.exists(src):
        print(f"[error] 路径不存在: {src}")
        print("        请给用户数据根文件夹、旧技能文件夹、备份 zip，或单独的 profile.md。")
        return 2
    report = []
    if os.path.isdir(src):
        rc = _import_folder(src, report)
    elif src.lower().endswith(".zip"):
        tmp = tempfile.mkdtemp(prefix="amw-import-")
        try:
            with zipfile.ZipFile(src) as z:
                z.extractall(tmp)
            # A zip may wrap everything in one top-level folder.
            entries = os.listdir(tmp)
            root = os.path.join(tmp, entries[0]) if len(entries) == 1 and os.path.isdir(os.path.join(tmp, entries[0])) else tmp
            rc = _import_folder(root, report)
        except (OSError, zipfile.BadZipFile) as e:
            print(f"[error] 无法解开 zip: {e}")
            return 2
    elif os.path.isfile(src):
        rc = _install_profile(src, "已导入画像")
        report.append("profile.md")
    else:
        print(f"[error] 无法识别的来源: {src}")
        return 2
    if rc:
        return rc
    cmd_init(None)
    print(f"[ok] 导入完成，共 {len(report)} 项 → {data_home()}")
    for r in report:
        print(f"     · {r}")
    return 0


def cmd_export(args):
    """Pack the whole data home into one zip for backup / moving to another machine."""
    p = paths()["home"]
    if not os.path.isdir(p):
        print(f"[error] 数据根不存在: {p}")
        return 2
    dst = os.path.abspath(os.path.expanduser(args.to)) if args.to else os.path.join(
        os.path.dirname(p), f"{SKILL_NAME}-data-{_stamp()}.zip")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    count = 0
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
        for root, dirs, files in os.walk(p):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for name in sorted(files):
                fp = os.path.join(root, name)
                rel = os.path.relpath(fp, p).replace("\\", "/")
                z.write(fp, f"{SKILL_NAME}/{rel}")
                count += 1
    print(f"[ok] 已打包 {count} 个文件 → {dst}")
    print("     这是你自己的数据，含真实需求文档和交付文件夹；交给别人前请自行检查。")
    return 0


def cmd_backup(_args):
    active = resolve_profile()
    if not active:
        print("[note] 没有画像可备份。")
        return 0
    b = _backup(active)
    print(f"[ok] 已备份 → {b}")
    return 0


def cmd_path(_args):
    p = resolve_profile()
    if p:
        print(p)
        return 0
    print("", end="")
    return 1


def cmd_version(_args):
    v = skill_version()
    if not v:
        print("[error] cannot read version: from SKILL.md frontmatter")
        return 2
    print(v)
    return 0


def cmd_stamp(_args):
    """Mark the profile as adapted to the running Skill version (auto-backup first)."""
    p = resolve_profile()
    sv = skill_version()
    if not p or not sv:
        print("[error] 需要同时有画像和可读的 SKILL.md 版本")
        return 2
    try:
        with open(p, "r", encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        print(f"[error] 无法读取画像: {e}")
        return 2
    b = _backup(p)
    if b:
        print(f"[backup] 适配前画像已备份 → {b}")
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(stamp_text(text, sv))
    print(f"[ok] 画像已标记为适配 Skill {sv}: {p}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="管理 ai-music-workflow 用户数据根与画像版本")
    sub = ap.add_subparsers(dest="cmd")

    sub.add_parser("init", help="创建统一数据根（幂等，不删任何东西）").set_defaults(func=cmd_init)
    sub.add_parser("paths", help="打印全部路径").set_defaults(func=cmd_paths)
    sub.add_parser("status", help="显示数据根与画像状态").set_defaults(func=cmd_status)
    sub.add_parser("check", help="体检：结构版本 + 旧数据 + 画像版本").set_defaults(func=cmd_check)
    sub.add_parser("migrate", help="把旧位置的数据复制进数据根（不删除）").set_defaults(func=cmd_migrate)
    sub.add_parser("backup", help="备份当前画像").set_defaults(func=cmd_backup)
    sub.add_parser("stamp", help="标记画像已适配当前版本（自动先备份）").set_defaults(func=cmd_stamp)
    sub.add_parser("path", help="只打印生效中的画像路径").set_defaults(func=cmd_path)
    sub.add_parser("version", help="打印当前 Skill 版本").set_defaults(func=cmd_version)

    i = sub.add_parser("import", help="整包导入数据根 / 旧技能 / zip / 单个 profile.md")
    i.add_argument("--from", dest="source", required=True)
    i.set_defaults(func=cmd_import)

    e = sub.add_parser("export", help="把整个数据根打包成 zip")
    e.add_argument("--to", dest="to", default=None)
    e.set_defaults(func=cmd_export)

    args = ap.parse_args()
    if not getattr(args, "func", None):
        ap.print_help()
        return 0
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())