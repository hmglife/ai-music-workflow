#!/usr/bin/env python3
"""Verify a delivery folder BEFORE it is handed to a music studio.

Every check below exists because that exact mistake happened while iterating this skill:
  * an English brief shipped with a Chinese ASSETS.md;
  * a long brief was shortened to fit Excel instead of growing the layout;
  * split rows left an un-merged label column and centred, cramped body text;
  * a wider reading column was offered as an option but never actually applied;
  * audio files referenced in the manifest were never copied into the folder;
  * a Submit Time date was invented instead of left blank.

Usage:
    python scripts/verify_delivery.py --out-dir <DELIVERY_DIR>
    python scripts/verify_delivery.py --out-dir <DELIVERY_DIR> --values values.json
    python scripts/verify_delivery.py --out-dir <DELIVERY_DIR> --lang en --json

`--values` is the same JSON object passed to build_requirement.py; when supplied, every field's
text is reconstructed from the workbook and compared verbatim, so a truncated or "polished to fit"
brief fails the gate. `--lang` overrides the language detected from the sheet name.

Exit code: 1 if any FAIL, else 0. WARNs are reported but are not fatal — e.g. reference audio
still waiting to be copied into the folder.
"""
import os
import re
import sys
import json
import argparse
import unicodedata

MAX_ROW_H = 409.5
LONG_TEXT_CHARS = 80
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
ASSET_REF_RE = re.compile(r"`((?:Image|Video|Audio|Other)/[^`]+)`")


def _dep_hint():
    here = os.path.dirname(os.path.abspath(__file__))
    return ("[missing dependency] openpyxl is not available in this interpreter.\n"
            "  Install it automatically (do NOT ask the designer to run pip):\n"
            f'    "{sys.executable}" "{os.path.join(here, "ensure_deps.py")}" --for excel')


def _norm(s):
    t = str(s).replace("：", " ").replace(":", " ")
    return re.sub(r"\s+", " ", t).strip().lower()


def _is_long(text):
    return isinstance(text, str) and (len(text) >= LONG_TEXT_CHARS or "\n" in text)


def _label_groups(ws):
    """Group rows by their column-A label; merged / empty A cells continue the previous group."""
    groups, cur = [], None
    for r in range(1, ws.max_row + 1):
        a = ws.cell(row=r, column=1).value
        b = ws.cell(row=r, column=2).value
        if a is not None and str(a).strip():
            cur = {"label": _norm(a), "row": r, "parts": []}
            groups.append(cur)
        if cur is not None and isinstance(b, str) and b.strip():
            cur["parts"].append(b)
    for g in groups:
        g["text"] = "\n".join(g["parts"]).strip()
    return groups


def _consecutive(rows):
    out, cur = [], []
    for r in rows:
        if cur and r != cur[-1] + 1:
            out.append(cur)
            cur = []
        cur.append(r)
    if cur:
        out.append(cur)
    return out


def verify(out_dir, values=None, lang=None):
    checks = []

    def add(name, status, detail=""):
        checks.append({"name": name, "status": status, "detail": detail})

    try:
        import openpyxl
    except ImportError:
        add("openpyxl", "FAIL", _dep_hint())
        return checks

    # --- workbook -------------------------------------------------------------------------
    if not os.path.isdir(out_dir):
        add("delivery folder", "FAIL", f"not found: {out_dir}")
        return checks
    books = sorted(p for p in os.listdir(out_dir)
                   if p.lower().endswith(".xlsx") and not p.startswith("~$"))
    if not books:
        add("workbook", "FAIL", "no .xlsx in the delivery folder")
        return checks
    book = os.path.join(out_dir, books[0])
    try:
        ws = openpyxl.load_workbook(book).active
    except Exception as e:
        add("workbook", "FAIL", f"cannot open {books[0]}: {e}")
        return checks
    add("workbook", "PASS", f"{books[0]} | sheet={ws.title} | rows={ws.max_row}")

    if len(books) > 1:
        add("single workbook", "WARN", f"extra workbooks present: {books[1:]}")

    # --- language of the manifest ---------------------------------------------------------
    detected = "cn" if CJK_RE.search(ws.title or "") else "en"
    want = lang or detected
    manifest_path = os.path.join(out_dir, "ASSETS.md")
    if not os.path.isfile(manifest_path):
        add("ASSETS.md", "FAIL", "missing — archive the designer's materials first")
        manifest = ""
    else:
        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = f.read()
        cjk = len(CJK_RE.findall(manifest))
        title_cn = bool(re.search(r"^#\s*素材清单", manifest, re.M))
        title_en = bool(re.search(r"^#\s*Asset manifest", manifest, re.M))
        wrong = (want == "en" and (title_cn or cjk > 20 or not title_en)) or \
                (want == "cn" and (not title_cn and cjk < 10))
        if wrong:
            add("manifest language", "FAIL",
                f"expected {want}; ASSETS.md title="
                f"{'Chinese' if title_cn else 'English' if title_en else 'missing'} "
                f"(CJK chars={cjk}) — regenerate with collect_assets.py --lang " + want)
        else:
            add("manifest language", "PASS", f"ASSETS.md matches {want} delivery")

    # --- referenced assets actually exist -------------------------------------------------
    refs = sorted(set(ASSET_REF_RE.findall(manifest)))
    missing = [r for r in refs if not os.path.exists(os.path.join(out_dir, r.replace("/", os.sep)))]
    if missing:
        add("referenced assets", "WARN",
            "not in the folder yet: " + ", ".join(missing))
    else:
        add("referenced assets", "PASS", f"{len(refs)} referenced file(s) present")

    # --- row heights / clamp --------------------------------------------------------------
    heights = {r: (ws.row_dimensions[r].height or 0) for r in range(1, ws.max_row + 1)}
    over = [r for r, h in heights.items() if h > MAX_ROW_H + 0.01]
    clamped = [r for r, h in heights.items()
               if h >= MAX_ROW_H - 0.01 and _is_long(ws.cell(row=r, column=2).value)]
    if over or clamped:
        add("row heights", "FAIL",
            f"over limit {over} / clamped long-text rows {clamped} — grow the layout, "
            "never shorten the brief")
    else:
        add("row heights", "PASS", f"max {max(heights.values()):.1f}pt <= {MAX_ROW_H}pt")

    # --- long text alignment --------------------------------------------------------------
    bad_align = []
    for r in range(1, ws.max_row + 1):
        b = ws.cell(row=r, column=2)
        if not _is_long(b.value):
            continue
        al = b.alignment
        if al.horizontal != "left" or al.vertical != "top" or not al.wrap_text:
            bad_align.append(f"B{r}({al.horizontal},{al.vertical})")
    if bad_align:
        add("body alignment", "FAIL",
            "long text must be top-left + wrapped: " + ", ".join(bad_align))
    else:
        add("body alignment", "PASS", "all long-text cells top-left + wrapped")

    # --- merged label column across split rows --------------------------------------------
    long_rows = [r for r in range(1, ws.max_row + 1)
                 if _is_long(ws.cell(row=r, column=2).value)]
    merges = [(m.min_row, m.max_row, m.min_col, m.max_col) for m in ws.merged_cells.ranges]
    unmerged = []
    for group in _consecutive(long_rows):
        if len(group) < 2:
            continue
        covered = any(mn <= group[0] and mx >= group[-1] and c1 <= 1 <= c2
                      for mn, mx, c1, c2 in merges)
        if not covered:
            unmerged.append(f"A{group[0]}:A{group[-1]}")
    if unmerged:
        add("merged labels", "FAIL",
            "label column not merged across split body rows: " + ", ".join(unmerged))
    else:
        add("merged labels", "PASS", "label column merged across every split block")

    # --- placeholders ---------------------------------------------------------------------
    leftovers = []
    for r in range(1, ws.max_row + 1):
        v = ws.cell(row=r, column=2).value
        if isinstance(v, str) and v.strip().startswith("<") and v.strip().endswith(">"):
            leftovers.append(f"B{r}:{v[:40]}")
    if leftovers:
        add("placeholders", "WARN",
            "angle-bracket values remain (may be intentional, e.g. <intro/loop>): "
            + "; ".join(leftovers[:5]))
    else:
        add("placeholders", "PASS", "no template placeholder text left")

    # --- images ---------------------------------------------------------------------------
    img_files = []
    img_dir = os.path.join(out_dir, "Image")
    if os.path.isdir(img_dir):
        img_files = [f for f in os.listdir(img_dir) if not f.startswith(".")]
    embedded = len(getattr(ws, "_images", []))
    picture_row = any("reference" in str(ws.cell(r, 1).value or "").lower()
                      and "picture" in str(ws.cell(r, 1).value or "").lower()
                      for r in range(1, ws.max_row + 1))
    if img_files and not embedded:
        add("reference picture", "WARN", "Image/ has files but the workbook embeds none")
    elif picture_row and not embedded and not img_files:
        add("reference picture", "WARN", "Reference/Picture row has no image yet")
    else:
        add("reference picture", "PASS", f"{embedded} embedded / {len(img_files)} archived")

    # --- reading column width + font consistency ------------------------------------------
    width = ws.column_dimensions["B"].width or 8.43
    body_len = sum(len(str(ws.cell(r, 2).value or "")) for r in long_rows)
    if width < 100 and body_len > 1500:
        add("reading column", "WARN",
            f"B={width:.1f} is narrow for {body_len} chars of body text — "
            "widen the template (or pass --col-width-b), don't cut the text")
    else:
        add("reading column", "PASS", f"B={width:.1f}, {body_len} chars of body text")
    fonts = {str(ws.cell(r, 2).font.name) for r in range(1, ws.max_row + 1)}
    add("font consistency", "PASS" if len(fonts) <= 1 else "WARN",
        ", ".join(sorted(fonts)))

    # --- field values verbatim (only when --values is given) ---------------------------------
    if values is not None:
        groups = _label_groups(ws)
        by_label = {}
        for g in groups:
            by_label.setdefault(g["label"], []).append(g)
        mismatches = []
        for key, val in values.items():
            nk = _norm(key)
            if nk not in by_label:
                mismatches.append(f"{key}: field missing")
                continue
            got = "\n".join(g["text"] for g in by_label[nk]).strip()
            want_txt = "" if val is None else str(val).strip()
            if got != want_txt:
                mismatches.append(f"{key}: {len(got)} chars in sheet vs {len(want_txt)} in JSON")
        if mismatches:
            add("content integrity", "FAIL",
                "text was changed / truncated: " + "; ".join(mismatches))
        else:
            add("content integrity", "PASS", f"{len(values)} field(s) reproduced verbatim")

        # A blank Submit Time must stay blank — never invent a deadline.
        for key, val in values.items():
            if "submit time" in _norm(key) or "提交时间" in _norm(key):
                got = "\n".join(g["text"] for g in by_label.get(_norm(key), [])).strip()
                if (val is None or str(val).strip() == "") and got:
                    add("submit time", "FAIL", f"invented a date: {got!r}")
                else:
                    add("submit time", "PASS", "blank / as supplied")
                break

    return checks


def main():
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("--out-dir", required=True, help="delivery folder containing the .xlsx")
    ap.add_argument("--values", help="values.json used to build the workbook (verbatim check)")
    ap.add_argument("--lang", choices=["en", "cn"], help="override the detected delivery language")
    ap.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = ap.parse_args()

    values = None
    if args.values:
        try:
            with open(args.values, "r", encoding="utf-8") as f:
                values = json.load(f)
        except (OSError, json.JSONDecodeError) as e:
            print(f"[error] cannot read --values: {e}")
            sys.exit(2)

    checks = verify(args.out_dir, values=values, lang=args.lang)
    if args.json:
        print(json.dumps({"checks": checks,
                          "failed": sum(c["status"] == "FAIL" for c in checks),
                          "warned": sum(c["status"] == "WARN" for c in checks)},
                         ensure_ascii=False, indent=2))
    else:
        for c in checks:
            line = f"[{c['status']}] {c['name']}"
            if c["detail"]:
                line += f" — {c['detail']}"
            print(line)
        n_fail = sum(c["status"] == "FAIL" for c in checks)
        n_warn = sum(c["status"] == "WARN" for c in checks)
        print(f"--- {len(checks) - n_fail - n_warn} PASS / {n_warn} WARN / {n_fail} FAIL ---")
    sys.exit(1 if any(c["status"] == "FAIL" for c in checks) else 0)


if __name__ == "__main__":
    main()
