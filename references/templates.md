# Template conventions

A **public release ships no Excel templates**. Templates belong to the designer: they carry their
house font, row heights and field habits. They live in the user data home at
`<DATA_HOME>/templates/` (resolve with `profile_store.py paths`), **not** in the skill folder.

`build_requirement.py` fills a template directly, so its fonts, row heights, column widths, fills
and borders become the deliverable's layout. **No template → the workflow gate blocks delivery:**
guide the `template` command and produce a template (a real past document, or `--blank` after
confirming). Omitting `--template` for the default two-column sheet is not a substitute.

## `template` — the third fixed command (after `init` and `distill`)

```
python scripts/make_template.py --source <real_doc.xlsx> \
  --out <DATA_HOME>/templates/<Type>.xlsx --clear-values
python scripts/build_requirement.py --inspect <DATA_HOME>/templates/<Type>.xlsx
```

Fonts, sizes, row heights and borders are kept; only the values are cleared into placeholders.
`--inspect` prints the exact JSON keys to use when filling it.

With no real document, `make_template.py --blank --out <DATA_HOME>/templates/Standard.xlsx`
builds a neutral two-column skeleton. It is a frame, not the designer's house style;
replace it with `--source <real brief>` once one is available.

Common **naming suggestions** (not shipped files): `Lobby_Story_Login.xlsx` (Lobby / Story /
Login), `Battle.xlsx`, `CG.xlsx` (with a `Time | Requirements List` block), `Feedback.xlsx`
(studio feedback, `Time | Feedback` block).

## Layout conventions

- Column A = field labels (`Music Type` / `Duration` / `Order of Music` / `Requirement` …).
- Column B = the value (placeholder text is overwritten on fill).
- Keep label text stable — it becomes the key in the values JSON. A label may wrap across two
  lines (`Reference\nPicture`); matching is whitespace-insensitive, so the key is the flat form
  (`"Reference Picture"`).
- For CG, keep the `Time | Requirements List` block; per-segment rows use labels like `0-Xs`.
- **Row heights are the design intent.** The filler only ever *grows* a row when its text needs
  more room, never shrinks it. Excel's hard maximum for ONE row is 409.5pt; since 2.1.0 an
  oversized body is split across inserted rows at numbered-section boundaries (text preserved
  verbatim, never shortened), the column-A label is merged across the block, long values are
  top-left aligned with a one-step indent, and line pitch is 1.7x with padding.
  `--no-expand-long-cells` restores the old clamp-and-warn behaviour; `--col-width-b <n>`
  overrides column B's width. A template is a frame, not a fixed layout.
- Never edit a template with a script that calls openpyxl's `delete_rows` directly — it moves
  cell values but leaves row heights behind, desynchronising every height below the cut.
