# Document channels — which tool produces which file

This skill runs in **WorkBuddy** and in **any other Skill-capable Agent** (Google Antigravity,
Claude Code, …). The document rules below are environment-aware. Picking the wrong channel
silently damages the deliverable. The hard rules are **based on measured behaviour**, not
assumptions — re-verify before changing them.

---

## 0. Three rules that never change, in any environment

1. **The core Excel (requirement / feedback doc) is produced by `scripts/build_requirement.py`
   filling a real template.** Not by a generic "create a workbook" generator, in any host.
2. **Images inside that Excel go through `build_requirement.py --image`.** Never a host in-cell image.
3. **Everything else prefers the host's built-in document tools when they exist**; when they don't,
   fall back to this skill's own scripts or plain Markdown. Never block the whole delivery because
   a host capability is missing. The setup gate is a different rule: init / distill / template
   must still complete before any delivery starts.

---

## 1. Detect the environment first

| Signal | Environment | What to use |
|---|---|---|
| `workbuddy-office-routing`, `workbuddy-sheetagent`, `workbuddy-docx`, `workbuddy-pptx`, `workbuddy-local-office-edit`, `workbuddy-pdf`, `present_files` are available | **WorkBuddy** | §2, left column |
| Those are absent, but the Agent has its own document / Office tools | **Other Agent** | §2, right column |
| No document tools at all | **Plain script environment** | `scripts/` only; Word/PPT degrades to Markdown |

Do not hardcode WorkBuddy tool names into a non-WorkBuddy run, and do not assume a host capability
exists just because this document mentions it.

---

## 2. Channel dispatch

| Job | WorkBuddy | Other Agent / plain script |
|---|---|---|
| Read existing Word / Excel / PDF / image | `workbuddy-office-routing` first → `workbuddy-docx` / `workbuddy-sheetagent`; PDF → `workbuddy-pdf`; images → the host's image viewer | host reader; else `scripts/read_materials.py` (`.docx` / `.xlsx` / `.xlsm` / `.txt` / `.md`) |
| **Generate the core Excel** | `scripts/build_requirement.py` | `scripts/build_requirement.py` |
| **Embed the Reference/Picture image** | `build_requirement.py --image` | `build_requirement.py --image` |
| Generate Word / PPT (only if asked) | `workbuddy-office-routing` → `workbuddy-docx` / `workbuddy-pptx` | host Office tool; if none, a same-named `.md` + a note |
| Fill the designer's own Word/PPT template | `workbuddy-local-office-edit` (via `workbuddy-office-routing`), replacing placeholders | host Office tool, same principle |
| Edit a finished deliverable | `workbuddy-office-routing` → `workbuddy-local-office-edit` (targeted cell write, keeps the live preview in sync) | re-run `build_requirement.py` |
| Pivot / analyse a finished workbook (a different, explicit job) | `workbuddy-sheetagent` | host spreadsheet tool |
| Present the delivery | `present_files` — Excel **and** `ASSETS.md` | list both full paths |

### WorkBuddy's forced routing (read this before fighting it)

WorkBuddy auto-loads `workbuddy-sheetagent` for spreadsheet work and `workbuddy-office-routing`
for local Word files. **That is expected and allowed.** Those channels are the right tool for
**reading**, **inspecting**, **post-hoc analysis** and the optional **Word/PPT** output. What they
must not do is **create or re-style the core Excel**: generic generators build a workbook from
scratch with their own styling and never read `<DATA_HOME>/templates/`, so the house font, row heights and
column widths are silently lost. Keep the template filler as the single writer of that file.

Older releases of this skill named those channels `tencent-docs-sheet-generation`,
`tencent-docs-routing`, `tencent-local-office-edit`, `sheet_insert_image`. Those names are
**obsolete** — use the current `workbuddy-*` skills above. If a host only exposes the older names,
the same split still applies: host tools for reading / Word / PPT, script for the core Excel.

### Non-WorkBuddy Agents

- The Excel pipeline is pure Python (`openpyxl`, installed by `scripts/ensure_deps.py`) and has
  **no WorkBuddy dependency** — it produces the same formatted document in any Agent.
- For Word/PPT, use whatever the host provides (its own file-writing plus a docx/pptx library, or
  a document-generation tool). If the host has none, write a same-named `.md` with the same fields
  into the delivery folder and tell the user Word/PPT isn't available here. **The Excel deliverable
  is still produced**, so the request never fails outright.
- `present_files` is WorkBuddy-only. Elsewhere, print the delivery folder and the two key paths.
- If `openpyxl` cannot be installed at all, follow the degraded path in SKILL.md → "Dependencies":
  host spreadsheet tool first, Markdown last, always with `ASSETS.md`.

---

## 3. The one hard rule: images in Excel

**Excel images must go through the template filler (`build_requirement.py --image`).**

Measured difference in how each channel stores a picture in a workbook:

| Channel | Storage | Cell XML | Opens correctly in |
|---|---|---|---|
| `build_requirement.py --image` | `xl/media/` + drawing anchor | normal | **Every** Excel / WPS / preview |
| host in-cell image tool | `xl/richData/media/` (Excel-365 "image in cell") | `t="e" vm="1"` → `<v>#VALUE!</v>` | Only Excel 365 / compatible viewers |

The requirement document is emailed to an outside music studio. If they open it in an older Excel,
in WPS, or in a mail preview, a rich-data image renders as **`#VALUE!`** — the Reference/Picture row
would show an error instead of the concept art. That is unacceptable for a deliverable, so:

- Reference/Picture in a **requirement / feedback Excel** → `build_requirement.py --image <path>`.
- An in-cell image is acceptable only when the user explicitly wants one in a workbook that is not
  going out to the studio.

Word and PPT have no such problem: the host channel writes `word/media/` and `ppt/slides/media/`,
i.e. ordinary embedded pictures that open everywhere. **Images in Word/PPT go through the host
channel normally.**

---

## 4. Working with WorkBuddy's local Office channel (Word / PPT / editing)

`workbuddy-local-office-edit` is the current name of the host's editor-SDK channel; its wrapper is
`edsdk.py` and it lives with that skill, not inside this one. Load `workbuddy-office-routing` first
— it decides which skill handles the file — then follow the chosen skill's own documented flow.
**Do not guess tool parameters**: the editor SDK requires `edsdk.py schema <tool>` before each
editing call, and several tools take nested objects.

Practical rules measured on real house-style templates:

- **Fill a template by replacing placeholders, not by appending.** Text inserted past the end of an
  existing styled document lands in a new, unstyled paragraph (`font=None`); find-and-replace keeps
  the run's font / size / colour. Same principle as the Excel template filler.
- **Multi-paragraph content must not be written with a single plain-text insert call** — newline
  characters are rejected. Use the skill's markdown / paragraph insertion tools instead. Markdown
  tables become real Word tables, which is what a CG timeline block needs.
- Save into the delivery folder; don't close a document the user is viewing.
- A WPS/Tencent local editor can silently split a wrapped two-line merged label (e.g.
  `Reference\nPicture`) into two rows on its first open/save. Before any later cell write, re-read
  column A to find the **live** row index instead of trusting the original `--inspect` numbers.

If no `workbuddy-*` skill is available, skip this section entirely — it describes WorkBuddy only.

---

## 5. Why generic routing must not own the core deliverable

Generic routing claims anything phrased "generate / make / create / turn into Excel" with no source
spreadsheet — which is exactly how Stage 2 is phrased. Those generators build a workbook from
scratch with their own styling and never read `<DATA_HOME>/templates/`, so the designer's house font and
row heights would be silently lost. Producing this skill's requirement / feedback document
therefore stays with the template filler. Generic routes remain fine for a genuinely different job
the user asks for on a finished file (e.g. "make a pivot table in this sheet").
