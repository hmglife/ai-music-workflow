#!/usr/bin/env python3
"""Delivery root: where generated requirement / feedback folders are stored.

Layout::

    <DELIVERY_ROOT>/<CATEGORY>/<DELIVERY_NAME>/<DELIVERY_NAME>.xlsx

* DELIVERY_ROOT is a user-level setting kept in <DATA_HOME>/workflow.json, so every
  task, workspace and Agent resolves the same folder. The default is the logical value
  "deliveries/" relative to <DATA_HOME>; absolute paths are stored only when the user
  chooses one.
* CATEGORY groups deliveries by project. It defaults to the PROJECT segment of the
  delivery name (20260901_GameX_StudioX_lobby_hero_music_order -> GameX). An unknown
  project goes to "_unsorted". Users can map a project to another folder name.
* Resolution order for the root: single-run --out > AI_MUSIC_WORKFLOW_DELIVERY_ROOT >
  workflow.json "delivery_root" > <DATA_HOME>/deliveries/.
* Older deliveries are not scanned automatically. When one cannot be found, ask the
  user where it is and run import_deliveries() (copy). Changing the root later with
  set_root() MOVES the existing deliveries to the new root.
* The onboarding question about the root is a reminder, not a gate.

Read functions never write. Standard library only.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
from pathlib import Path

DEFAULT_ROOT = "deliveries/"
ENV_VAR = "AI_MUSIC_WORKFLOW_DELIVERY_ROOT"
SOURCES = ("default", "user", "imported")
UNSORTED = "_unsorted"
UNKNOWN_PROJECTS = {"MUSIC", "PROJECT", ""}

DEFAULTS = {
    "delivery_root": DEFAULT_ROOT,
    "delivery_root_source": "default",
    "delivery_root_prompted": False,
    "delivery_categories": {},
}

DELIVERY_NAME_RE = re.compile(
    r"^(?P<date>\d{8})_(?P<project>[A-Za-z0-9]+)_[A-Za-z0-9]+(?:_[A-Za-z0-9]+)*"
    r"_(?:music_order|music_feedback_v\d+)$")
CATEGORY_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")

PROMPT_TEXT = ("需求文档默认存放在 {path}，会按项目分文件夹（例如 GameX/）。"
               "要换成别的目录吗？不换也可以，之后随时能改。")
INVALID_TEXT = "设置的交付目录现在无法使用：{path}。要换一个目录，还是改回默认位置？"


# --------------------------------------------------------------------------- config
def config_file(home: Path) -> Path:
    return Path(home) / "workflow.json"


def read_config(home: Path) -> dict:
    p = config_file(home)
    if not p.is_file():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def write_config(home: Path, cfg: dict) -> None:
    p = config_file(home)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def effective_config(home: Path, cfg: dict | None = None) -> dict:
    """Config with defaults filled in, computed in memory (no write).

    A hand-edited custom root that still says source=default is treated as a user
    setting; otherwise the designer would be asked again about a path they chose.
    """
    cfg = dict(read_config(home) if cfg is None else cfg)
    for k, v in DEFAULTS.items():
        cfg.setdefault(k, dict(v) if isinstance(v, dict) else v)
    if cfg.get("delivery_root_source") not in SOURCES:
        cfg["delivery_root_source"] = "default"
    if not isinstance(cfg.get("delivery_categories"), dict):
        cfg["delivery_categories"] = {}
    if cfg.get("delivery_root") != DEFAULT_ROOT and cfg["delivery_root_source"] == "default":
        cfg["delivery_root_source"] = "user"
    return cfg


def _save(home: Path, cfg: dict) -> None:
    write_config(home, {**read_config(home), **cfg})


def save_defaults(home: Path) -> dict:
    """Persist missing keys without overwriting existing values. Called by init."""
    raw = read_config(home)
    cfg = effective_config(home, raw)
    if any(raw.get(k) != cfg[k] for k in DEFAULTS):
        _save(home, {k: cfg[k] for k in DEFAULTS})
    return cfg


# --------------------------------------------------------------------------- paths
def resolve(home: Path, cfg: dict | None = None, override: str | None = None,
            env: dict | None = None) -> Path:
    """Absolute delivery root. 'override' is a single-run --out value."""
    cfg = effective_config(home, cfg)
    env = os.environ if env is None else env
    raw = override or env.get(ENV_VAR) or cfg.get("delivery_root") or DEFAULT_ROOT
    p = Path(raw).expanduser()
    if not p.is_absolute():
        p = Path(home) / p
    return p.resolve()


def parse_name(name: str) -> dict | None:
    m = DELIVERY_NAME_RE.match(name)
    return m.groupdict() if m else None


def _loose_project(name: str) -> str:
    """Second segment of a date-first name that does not follow the formula exactly."""
    segs = name.split("_")
    if (len(segs) >= 3 and re.fullmatch(r"\d{8}", segs[0])
            and re.fullmatch(r"[A-Za-z0-9]+", segs[1])):
        return segs[1]
    return ""


def category_for(name: str, cfg: dict | None = None, explicit: str | None = None) -> str:
    """Folder that groups this delivery: explicit > project mapping > project code."""
    if explicit:
        if not CATEGORY_RE.match(explicit):
            raise ValueError(f"category must use ASCII letters, digits, '_' or '-': {explicit!r}")
        return explicit
    cfg = cfg or {}
    parts = parse_name(name)
    project = parts["project"] if parts else _loose_project(name)
    if not project or project.upper() in UNKNOWN_PROJECTS:
        return UNSORTED
    mapped = (cfg.get("delivery_categories") or {}).get(project)
    return mapped if mapped and CATEGORY_RE.match(mapped) else project


def delivery_dir(home: Path, name: str, category: str | None = None,
                 override: str | None = None, create: bool = False) -> Path:
    cfg = effective_config(home)
    d = resolve(home, cfg, override=override) / category_for(name, cfg, category) / name
    if create:
        d.mkdir(parents=True, exist_ok=True)
    return d


def writable(path: Path) -> bool:
    """True when the folder exists and is writable, or its nearest existing parent is."""
    p = Path(path)
    while not p.exists():
        if p.parent == p:
            return False
        p = p.parent
    return p.is_dir() and os.access(p, os.W_OK)


# --------------------------------------------------------------------------- state
def status(home: Path, gate_passed: bool = False, override: str | None = None) -> dict:
    """Pure state, no writes."""
    cfg = effective_config(home)
    path = resolve(home, cfg, override=override)
    valid = writable(path)
    source = cfg["delivery_root_source"]
    needs_onboarding = (valid and gate_passed and override is None and source == "default"
                        and not cfg.get("delivery_root_prompted"))
    message = ""
    if not valid:
        message = INVALID_TEXT.format(path=path)
    elif needs_onboarding:
        message = PROMPT_TEXT.format(path=path)
    return {
        "root": str(path),
        "source": source,
        "prompted": bool(cfg.get("delivery_root_prompted")),
        "valid": valid,
        "single_run_override": bool(override),
        "categories": cfg.get("delivery_categories", {}),
        "needs_onboarding": needs_onboarding,
        "needs_invalid_prompt": not valid,
        "message": message,
    }


def mark_prompted(home: Path) -> dict:
    cfg = effective_config(home)
    cfg["delivery_root_prompted"] = True
    _save(home, cfg)
    return {"prompted": True, "source": cfg["delivery_root_source"],
            "root": str(resolve(home, cfg))}


def mark_imported(home: Path) -> dict:
    cfg = effective_config(home)
    cfg["delivery_root_source"] = "imported"
    cfg["delivery_root_prompted"] = True
    _save(home, cfg)
    return {"source": "imported", "prompted": True, "root": str(resolve(home, cfg))}


def set_category(home: Path, project: str, folder: str) -> dict:
    if not re.fullmatch(r"[A-Za-z0-9]+", project or ""):
        raise ValueError(f"project code must use ASCII letters or digits: {project!r}")
    if not CATEGORY_RE.match(folder or ""):
        raise ValueError(f"category must use ASCII letters, digits, '_' or '-': {folder!r}")
    cfg = effective_config(home)
    cfg["delivery_categories"][project] = folder
    _save(home, cfg)
    return {"project": project, "category": folder}


# --------------------------------------------------------------------------- listing
def _is_delivery(d: Path) -> bool:
    return d.is_dir() and (bool(DELIVERY_NAME_RE.match(d.name))
                           or (d / f"{d.name}.xlsx").is_file())


def list_deliveries(home: Path, query: str = "", root: Path | None = None) -> list[dict]:
    """Deliveries under the root: <root>/<category>/<name>, plus flat <root>/<name>."""
    root = Path(root) if root else resolve(home)
    out: list[dict] = []
    if not root.is_dir():
        return out
    for first in sorted(root.iterdir()):
        if _is_delivery(first):
            candidates = [(first, None)]
        elif first.is_dir():
            candidates = [(d, first.name) for d in sorted(first.iterdir()) if _is_delivery(d)]
        else:
            continue
        for d, cat in candidates:
            if query and query.lower() not in d.name.lower():
                continue
            out.append({"name": d.name, "category": cat, "path": str(d)})
    return out


# --------------------------------------------------------------------------- copy / move
def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _tree(d: Path) -> dict:
    return {f.relative_to(d).as_posix(): f for f in d.rglob("*") if f.is_file()}


def _same_tree(a: Path, b: Path) -> bool:
    ta, tb = _tree(a), _tree(b)
    if set(ta) != set(tb):
        return False
    return all(ta[k].stat().st_size == tb[k].stat().st_size and _sha(ta[k]) == _sha(tb[k])
               for k in ta)


def find_delivery_folders(src: Path, max_depth: int = 4) -> list[Path]:
    """Delivery folders at or below 'src' (the folder itself counts)."""
    src = Path(src)
    if _is_delivery(src):
        return [src]
    found: list[Path] = []
    base = len(src.parts)
    for cur, dirs, _files in os.walk(src):
        cur_p = Path(cur)
        if len(cur_p.parts) - base >= max_depth:
            dirs[:] = []
            continue
        keep = []
        for d in sorted(dirs):
            if d.startswith("."):
                continue
            if _is_delivery(cur_p / d):
                found.append(cur_p / d)
            else:
                keep.append(d)
        dirs[:] = keep
    return found


def _transfer(folders: list[Path], home: Path, root: Path, move: bool,
              category: str | None = None) -> dict:
    cfg = effective_config(home)
    report: dict = {"copied": [], "moved": [], "skipped_identical": [],
                    "conflicts": [], "errors": []}
    for src in folders:
        try:
            dst = root / category_for(src.name, cfg, category) / src.name
            if src.resolve() == dst.resolve():
                report["skipped_identical"].append(str(dst))
                continue
            if dst.exists():
                if _same_tree(src, dst):
                    report["skipped_identical"].append(str(dst))
                    if move:
                        shutil.rmtree(src)
                else:
                    report["conflicts"].append({"source": str(src), "target": str(dst)})
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(src, dst)
            if not _same_tree(src, dst):
                shutil.rmtree(dst, ignore_errors=True)
                report["errors"].append({"source": str(src), "error": "verification failed"})
                continue
            if move:
                shutil.rmtree(src)
                report["moved"].append(str(dst))
            else:
                report["copied"].append(str(dst))
        except (OSError, ValueError) as e:
            report["errors"].append({"source": str(src), "error": str(e)})
    return report


def import_deliveries(home: Path, src: Path, category: str | None = None) -> dict:
    """COPY older delivery folders into the current root. Originals stay where they are."""
    src = Path(src).expanduser()
    if not src.exists():
        return {"error": f"path not found: {src}"}
    folders = find_delivery_folders(src)
    root = resolve(home)
    report = _transfer(folders, home, root, move=False, category=category)
    report.update({"found": len(folders), "root": str(root)})
    return report


def _remove_empty_dirs(top: Path) -> None:
    for cur, _dirs, _files in sorted(os.walk(top), key=lambda t: -len(t[0])):
        try:
            Path(cur).rmdir()
        except OSError:
            pass


def set_root(home: Path, path: str | Path, move_existing: bool = True,
             source: str = "user") -> dict:
    """Change the default root. Existing deliveries are MOVED (copy, verify, delete)."""
    cfg = effective_config(home)
    old_root = resolve(home, cfg)
    given = Path(str(path)).expanduser()
    new_root = given.resolve() if given.is_absolute() else (Path(home) / given).resolve()
    stored = str(new_root) if given.is_absolute() else given.as_posix().rstrip("/") + "/"
    if not writable(new_root):
        return {"error": f"cannot write to {new_root}"}
    if new_root != old_root and str(new_root).startswith(str(old_root) + os.sep):
        return {"error": "the new root cannot be inside the current root"}
    report: dict = {"moved": [], "skipped_identical": [], "conflicts": [], "errors": []}
    if move_existing and old_root.is_dir() and old_root != new_root:
        folders = [Path(x["path"]) for x in list_deliveries(home, root=old_root)]
        # Check every target first: a conflict must leave everything where it was.
        conflicts = [{"source": str(f), "target": str(new_root / category_for(f.name, cfg) / f.name)}
                     for f in folders
                     if (new_root / category_for(f.name, cfg) / f.name).exists()
                     and not _same_tree(f, new_root / category_for(f.name, cfg) / f.name)]
        if conflicts:
            return {"error": "some deliveries already exist in the new root with different "
                             "content; nothing was moved and the setting was not changed",
                    **report, "conflicts": conflicts,
                    "old_root": str(old_root), "new_root": str(new_root)}
        r = _transfer(folders, home, new_root, move=True)
        for k in report:
            report[k] = r.get(k, [])
        if report["conflicts"] or report["errors"]:
            return {"error": "some deliveries were not moved; the setting was not changed",
                    **report, "old_root": str(old_root), "new_root": str(new_root)}
        _remove_empty_dirs(old_root)
    new_root.mkdir(parents=True, exist_ok=True)
    cfg["delivery_root"] = stored
    cfg["delivery_root_source"] = source if source in SOURCES else "user"
    cfg["delivery_root_prompted"] = True
    _save(home, cfg)
    return {"root": str(new_root), "source": cfg["delivery_root_source"],
            "old_root": str(old_root), **report}