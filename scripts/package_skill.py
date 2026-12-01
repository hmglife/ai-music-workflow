#!/usr/bin/env python3
"""Package this skill into a shareable, version-stamped zip — and refuse to leak private data.

Why this exists as a script rather than a documented procedure: the exclusion list is the only
thing standing between a shared package and one designer's private material. A rule written in a
README gets skipped; a rule written here cannot be. The build **fails** rather than warns when it
finds something that must not ship.

Two build modes:
  - default   : a full copy for your own use / backup (personal templates included)
  - --public  : the GitHub / SkillHub release. Excludes every personal Excel template, the local
    SkillHub icon and installer metadata, and refuses to build if an absolute path from the
    author's machine leaked into any shipped text file.

As of 2.0.0 the skill folder contains **zero personal data**: profile, inbox, templates and
tuning notes all live in the user data home (`~/Documents/ai-music-workflow/`, see
profile_store.py). The rules below are therefore DEFENCE IN DEPTH — the build still fails if any
private file is ever dropped back into the skill folder.

What must never be packaged:
  - any `data/` folder inside the skill (profile / inbox / templates / feedback)
  - installer metadata (`_meta.json` …), the local SkillHub icon, caches, editor cruft
  - in --public mode: any shipped text file containing an absolute path from the author's machine,
    and dotfiles such as `.gitignore` (some Skill hubs reject them). The GitHub repository still
    keeps its own `.gitignore` as a development guard; only the distributed package excludes it.

Usage:

    python scripts/package_skill.py                    # -> dist/ai-music-workflow-<version>.zip
    python scripts/package_skill.py --public          # public release: empty templates
    python scripts/package_skill.py --public --check  # audit only, build nothing
    python scripts/package_skill.py --out-dir <dir>   # write somewhere else

The version is read from the `version:` field in SKILL.md frontmatter — the single source of truth.
Each build gets its own filename, so previous releases stay available to roll back to.

No third-party dependencies — standard library only.
"""
import os
import re
import sys
import json
import zipfile
import argparse

SKILL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def public_skill_name():
    """The name on the zip and its top-level folder — NOT the install folder name.

    SkillHub-style installers append a suffix (ai-music-workflow__skillhub). Using that folder
    name would ship a package whose top level doesn't match the skill's `name:` field. The
    frontmatter is the single source of truth; the suffix-free folder name is the fallback.
    """
    try:
        with open(os.path.join(SKILL_ROOT, "SKILL.md"), "r", encoding="utf-8") as f:
            head = f.read(4000)
    except OSError:
        head = ""
    m = re.search(r'^name:\s*"?([^"\n]+)"?\s*$', head, re.M)
    return m.group(1).strip() if m else os.path.basename(SKILL_ROOT).split("__")[0]


SKILL_NAME = public_skill_name()

# Files that are local to one machine or one person, never part of the skill.
EXCLUDE_NAMES = {"_user_meta.json", "_skillhub_meta.json", "_knot_meta.json", "_meta.json",
                 ".DS_Store", "Thumbs.db", "desktop.ini"}
EXCLUDE_DIRS = {"__pycache__", ".git", ".idea", ".vscode", "dist", "node_modules"}
EXCLUDE_SUFFIX = (".pyc", ".pyo", ".bak", ".tmp", ".orig", ".swp")
# Defence in depth (2.0.0): the skill folder should have NO data/ at all. These rules still
# fail the build if a designer's files are ever dropped back in.
PRIVATE_DIRS = ("data/inbox/", "data/feedback/")
# Path prefixes that are personal outright.
PRIVATE_PREFIXES = ("data/profile",)

# --- public release -------------------------------------------------------------------------
PUBLIC_EXCLUDE_NAMES = {"_icon.jpg", ".gitignore"}  # some Skill hubs reject dotfiles
PUBLIC_TEMPLATE_DIR = "data/templates/"
PUBLIC_TEMPLATE_SUFFIXES = (".xlsx", ".xlsm", ".xls")
# Generic patterns, never a list of real project names: a shipped text file must not carry
# an absolute path from the author's machine. These are deliberately host-agnostic.
LOCAL_PATH_PATTERNS = (r"[A-Za-z]:\\Users\\", r"/Users/", r"/home/")


def read_version():
    """Single source of truth: the version field in SKILL.md frontmatter."""
    path = os.path.join(SKILL_ROOT, "SKILL.md")
    try:
        with open(path, "r", encoding="utf-8") as f:
            head = f.read(4000)
    except OSError as e:
        print(f"[error] cannot read SKILL.md: {e}")
        return None
    m = re.match(r"^---\s*\n(.*?)\n---", head, re.S)
    if not m:
        print("[error] SKILL.md has no YAML frontmatter")
        return None
    v = re.search(r'^version:\s*"?([^"\n]+)"?\s*$', m.group(1), re.M)
    if not v:
        print('[error] no version field in SKILL.md frontmatter. Add e.g.  version: "1.0.0"')
        return None
    version = v.group(1).strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        print(f'[warn] version "{version}" is not MAJOR.MINOR.PATCH; see CHANGELOG.md')
    return version


def classify(rel, name, public=False):
    """Return None to include, or a reason string to exclude."""
    if name in EXCLUDE_NAMES:
        return "local metadata"
    if name.endswith(EXCLUDE_SUFFIX):
        return "build/editor artefact"
    if any(rel.startswith(p) for p in PRIVATE_PREFIXES):
        return "PRIVATE: distilled profile"
    for d in PRIVATE_DIRS:
        if rel.startswith(d) and name != ".gitkeep":
            return f"PRIVATE: contents of {d}"
    if public:
        if name in PUBLIC_EXCLUDE_NAMES:
            return "PUBLIC: local installer asset"
        if rel.startswith(PUBLIC_TEMPLATE_DIR) and name.lower().endswith(PUBLIC_TEMPLATE_SUFFIXES):
            return "PUBLIC: designer's private Excel template"
    return None


def walk_skill(public=False):
    """Yield (abs_path, rel_path, exclude_reason_or_None) for every file in the skill."""
    for root, dirs, files in os.walk(SKILL_ROOT):
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
        for f in sorted(files):
            p = os.path.join(root, f)
            rel = os.path.relpath(p, SKILL_ROOT).replace("\\", "/")
            yield p, rel, classify(rel, f, public)


def audit(entries):
    """Report what will be excluded. Private material is reported loudly."""
    private = [(rel, why) for _, rel, why in entries if why and why.startswith("PRIVATE")]
    other = [(rel, why) for _, rel, why in entries if why and not why.startswith("PRIVATE")]
    if private:
        print(f"[privacy] {len(private)} private file(s) found and will be EXCLUDED:")
        for rel, why in private[:5]:
            print(f"          - {rel}  ({why})")
        if len(private) > 5:
            print(f"          - …and {len(private) - 5} more")
    if other:
        print(f"[skip] {len(other)} local/build file(s): {[r for r, _ in other][:4]}"
              + (" …" if len(other) > 4 else ""))
    return private, other


def scan_local_paths(entries):
    """Public build only: shipped text must not contain the author's absolute machine paths."""
    bad = []
    for p, rel, why in entries:
        if why is not None or not rel.endswith((".md", ".py", ".txt", ".json")):
            continue
        # This file defines the patterns as string literals — scanning it would match its own rules.
        if rel == "scripts/package_skill.py":
            continue
        try:
            with open(p, "r", encoding="utf-8") as f:
                text = f.read()
        except (OSError, UnicodeDecodeError):
            continue
        if any(re.search(pat, text) for pat in LOCAL_PATH_PATTERNS):
            bad.append(rel)
    return bad


def verify_package(zip_path, public=False):
    """Re-open the built zip and prove nothing private got in. Belt and braces."""
    with zipfile.ZipFile(zip_path) as z:
        names = z.namelist()
        bad = []
        for n in names:
            rel = n.split(f"{SKILL_NAME}/", 1)[-1]
            base = os.path.basename(rel)
            if classify(rel, base, public):
                bad.append(n)
        broken = z.testzip()
    return bad, broken, len(names)


def main():
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("--out-dir", default=os.path.join(SKILL_ROOT, "dist"),
                    help="where to write the zip (default: <skill>/dist)")
    ap.add_argument("--public", action="store_true",
                    help="public release: exclude personal templates / icon / metadata, "
                         "and fail if a local absolute path leaked into shipped text")
    ap.add_argument("--check", action="store_true",
                    help="audit what would be included/excluded, but build nothing")
    args = ap.parse_args()

    version = read_version()
    if not version:
        return 2

    entries = list(walk_skill(args.public))
    included = [(p, rel) for p, rel, why in entries if why is None]
    audit(entries)

    if args.public:
        leaked = scan_local_paths(entries)
        if leaked:
            print("[FAIL] local absolute path(s) found in files that would be published:")
            for rel in leaked:
                print(f"       - {rel}")
            print("       Redact them before building a public release.")
            return 1
        print("[public] personal templates / local icon / installer metadata excluded; "
              "shipped text scanned for local paths")

    mode = "  [PUBLIC]" if args.public else ""
    print(f"[info] {SKILL_NAME} v{version} — {len(included)} file(s) to package{mode}")
    if args.check:
        print("[check] audit only, nothing written.")
        return 0

    out_dir = os.path.abspath(os.path.expanduser(args.out_dir))
    os.makedirs(out_dir, exist_ok=True)
    zip_path = os.path.join(out_dir, f"{SKILL_NAME}-{version}.zip")

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for p, rel in included:
            z.write(p, f"{SKILL_NAME}/{rel}")

    bad, broken, count = verify_package(zip_path, args.public)
    if bad:
        # Should be unreachable; if it happens, the package is unsafe to share.
        os.remove(zip_path)
        print(f"[FAIL] private/excluded files ended up in the package: {bad}")
        print("       The package was deleted. Fix the exclusion rules before sharing.")
        return 1
    if broken:
        os.remove(zip_path)
        print(f"[FAIL] zip integrity check failed at {broken}; package deleted.")
        return 1

    size_kb = os.path.getsize(zip_path) / 1024
    # relpath() raises ValueError on Windows when the zip and the current workspace are on
    # different drives (e.g. skill on C:, workspace on E:). The package is already built and
    # verified at this point — a cosmetic path must never make a good build look like a failure.
    try:
        shown = os.path.relpath(zip_path, os.getcwd())
    except ValueError:
        shown = zip_path
    print(f"[ok] {shown}")
    print(f"     {count} entries, {size_kb:.1f} KB — verified clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
