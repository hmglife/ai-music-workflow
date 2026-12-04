# Excel layout and the quality gate

What `build_requirement.py` guarantees, and what `verify_delivery.py` checks. Do not hand-patch
generated workbooks; regenerate them.

## What the filler guarantees

`build_requirement.py` enforces these, so don't hand-patch the output:
- **Template heights are floors, never overwritten.** A row only grows when its wrapped text needs
  more room, so the designer's house layout (e.g. 60pt field rows) survives.
- **A template is a frame, not a fixed layout.** Excel hard-limits ONE row to 409.5pt, so a long
  requirement body cannot simply be given a taller row. By default the script inserts rows below
  the oversized cell and distributes the text across them (numbered sections stay together, text
  is never shortened or dropped), then re-locates the reference picture and re-fits every row.
  The column-A label is then vertically merged across all of those rows, so one field label
  spans its whole body instead of leaving a stack of empty, grid-lined label cells
  (`--no-merge-labels` disables it). Fonts, borders, column widths and field order are untouched.
  `--no-expand-long-cells` restores the old clamp-and-warn behaviour; `--col-width-b <n>` widens
  column B when a wider reading column is genuinely wanted. Never solve an over-long brief by
  cutting real requirements. A single cell that still exceeds the limit after expansion is clamped
  with a `[warn]`.
- **Long text reads as paragraphs, not a centred wall.** Multi-line / long values in column B are
  top-left aligned with a one-step indent, at 1.7x line pitch plus 12pt cell padding; short field
  values keep the template's centred look. The block splitter uses those same constants, so every
  produced block fits inside one Excel row.
- **Line-count estimates use each cell's real font size and column width**, counting CJK characters
  as double width.
- **Labels match whitespace-insensitively**, so a template label wrapped as `Reference\nPicture` is
  filled by the key `"Reference Picture"`.
- **Unmatched keys are reported as `[warn]`** (and appended with the template's styling) instead of
  silently vanishing.
- **Trailing blank rows get no inherited height**, so documents don't end in stretched empty rows.
- **`--clean-placeholders` shifts row heights along with deleted rows.** openpyxl's `delete_rows`
  moves cell values but leaves `row_dimensions` behind — a wrapper fixes this. Never call
  `delete_rows` directly on these templates.
- **`--clean-placeholders` never deletes a row this run filled in.** Real feedback can legitimately
be written inside angle brackets ("<quite good overall, but the chorus is too full>"); such a value would otherwise look
  like an unfilled `<...>` placeholder and be silently dropped.
- **Values don't have to be strings.** Numbers pass through, booleans become Yes/No, and a list
  becomes newline-separated lines (handy for multi-point requirements). Nothing raises.
- **Inherited date formats are neutralised.** Some template cells carry a `mm-dd-yy` number format
  from the original documents; writing `2026` into one would render as 1905-07-18. Any filled cell
  gets a General format unless the value really is a date object.
- **Missing/invalid inputs fail with a clear `[error]`**, not a traceback: absent template, absent
  or malformed data file, non-object JSON, unreadable image.

## Quality gate checks

```bash
python <skill>/scripts/verify_delivery.py --out-dir <DELIVERY_DIR> --values <values.json>
```

Exit code 1 means at least one FAIL. WARN is not fatal but must be reported to the designer.

| Check | How it is enforced |
|---|---|
| Manifest language matches the brief language | `collect_assets.py --lang en\|cn\|auto`; the gate compares the manifest language with the sheet name |
| Requirement text preserved verbatim | row splitting grows the layout; the gate compares every field against `values.json` |
| Label cells merged across split rows | `build_requirement.py` merges column A; the gate checks merged ranges |
| Long text readable (alignment, pitch, width) | top-left + indent + 1.7x pitch + reading column baseline 150; the gate checks alignment and width |
| Layout parameters applied to the templates | the baseline (templates + profile) carries them, not a single output file |
| No missing assets, invented deadline or stale placeholders | the gate lists missing relative asset paths, compares values, flags angle-bracket leftovers |

## Template defaults

`make_template.py --blank` writes column A = 20, column B = 150 and thin black borders on every
label and value cell. A template built with `--source` keeps the source document's widths, borders,
fonts and row heights.