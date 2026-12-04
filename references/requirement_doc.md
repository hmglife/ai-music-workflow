# Stage 2 — Requirement document (Excel) procedure

Goal: turn the designer's raw idea into a **polished, professional, template-conformant Excel**
requirement document, written in their voice (per the distilled profile).

The Excel structure must be **consistent** (driven by a template) while still letting you improve
clarity and layout — the designer isn't a document-formatting expert; you are.

---

## Step 1 — Confirm the brief
Collect the requirement from the user's message. Then fill gaps with **targeted** questions only —
mirror the question style in the distilled profile; don't interrogate.

Checklist of fields to nail down (skip ones already clear, adapt to the chosen template):
- project / module
- scene & usage (e.g. CG cutscene, main lobby, battle)
- mood / tone
- reference track or reference style
- length
- structure (intro / loop / build / end …)
- loop? how it loops
- instrument / instrumentation preferences
- deliverable format (wav/mp3, stems?, bpm?)
- deadline

Echo back a one-paragraph confirmed brief before generating, so the user can correct it.

### Reference materials (encouraged — and always archived)
The designer can attach a reference image (concept art, a key visual, or a **screenshot from a
reference video**), reference footage, or a temp track. Video content itself can't be read, so ask
for a still when the musical intent depends on what's on screen.

**Every provided file gets archived into the delivery folder** so the document ships with its
originals:
```bash
python <skill>/scripts/collect_assets.py \
  --out-dir <DELIVERY_DIR> \
  --asset <each file or folder the designer gave> \
  --note "<path>=<what it is / what the music should take from it>" \
  --lang <en|cn>
```
`ASSETS.md` is part of the delivery, so its language must match the brief (`en` for StudioX,
`cn` for a domestic team). With the default `auto` it follows the delivered workbook's sheet name
or the note language; pass it explicitly whenever the delivery language is known.
Then reference the archived relative paths inside the brief (e.g. "recording at `Video/xxx.mp4`,
0:12 is a key sync point") and embed the key image at the Reference/Picture row (Step 4 `--image`), using the
archived copy so document and asset stay together. Files land in `Image/` `Video/` `Audio/`
`Other/` directly inside the delivery folder. Get `<DELIVERY_DIR>` from the script before archiving:
```bash
python <skill>/scripts/workflow.py delivery-dir --name <DELIVERY_NAME> --create
```
`<DELIVERY_NAME>` follows SKILL.md → "Deliveries" (`<YYYYMMDD>_<PROJECT>_<STUDIO>_<SCENE>_<SUBJECT>_music_order`).

File names inside the delivery: keep a descriptive original name (`Reference Music.wav`). Rename
meaningless ones (`IMG_1234.jpg`, `audio_final_3.wav`) after copying, in the style of the
designer's archive — `20260901 Hero Login Motif Reference1.wav`, `Hero_Key_Visual.jpg`,
`Arena_Scene_Still.png` — then re-run `collect_assets.py --out-dir <DELIVERY_DIR>` (no `--asset`)
to refresh `ASSETS.md`.

## Step 2 — Choose a template
Templates live in `<DATA_HOME>/templates/`. Different music types use different templates so the output
stays structurally consistent within each type.

**Formatting & fonts are inherited from the template.** Templates are real, formatted documents, so
filling one automatically preserves the designer's house font, font sizes, row heights, column
widths, fills and borders — do not re-style; just fill. (If you need a fresh template, build it from
one of the designer's real documents with `scripts/make_template.py`, which keeps all formatting.)

Templates are **two-column vertical layouts**: column A = field labels, column B = values
(placeholder text in B is overwritten on fill). The CG template additionally has a timeline-align
block: a `Time | Requirements List` header followed by per-segment rows (`0-Xs`, `X-Ys`, …) and a
`PS:` row — fill those by using the segment label (e.g. `"0-Xs"`) as a key in the values JSON.

> **Never assume which templates exist.** A public release ships none — whatever is in
> `<DATA_HOME>/templates/` was created by the template command. List that folder at runtime;
> one designer may have `Lobby_Story_Login.xlsx` and `Battle.xlsx`, another `CG.xlsx` or
> `Feedback.xlsx`. `references/templates.md` describes common names, but the folder is the
> source of truth. The public package also ships no sample briefs, only a format note.

1. List the `.xlsx` files that actually exist. If several fit, ask which one (recommend based on the
   brief's scene).
2. Inspect the chosen template's structure with:
   ```bash
   python <skill>/scripts/build_requirement.py --inspect <DATA_HOME>/templates/<name>.xlsx
   ```
   This prints the template's field layout (which cells / columns are the labels and where values go),
   plus a ready-to-copy list of JSON keys.

### If template has not been completed yet
- Guide the template command first (a real past document, or `--blank` after confirming); if the gate
  reports an earlier missing command (init / distill), do that one first.
- If they give a past *document* rather than a blank template, convert it into a reusable template
  yourself (never ask them to run the command):
  ```bash
  python <skill>/scripts/make_template.py --source <past_doc.xlsx> \
    --out <DATA_HOME>/templates/<Type>.xlsx --clear-values
  ```
- Record the field map with `--inspect` (see `references/templates.md` for the convention), then
  fill it with `build_requirement.py`.
- With no real document, confirm once and run `make_template.py --blank --out
  <DATA_HOME>/templates/Standard.xlsx`; say plainly that this neutral frame does not inherit
  the house font/layout. **Never omit `--template` to skip the `template` command** — the gate blocks it.

## Step 3 — Polish the content
Rewrite the requirement professionally:
- Follow the distilled profile for **voice, field set, and music-type conventions**.
- Follow the **template** for which fields must be present and their order.
- Improve clarity, fix vague descriptions, structure references properly, normalize terminology.
- Do not invent requirements the user didn't intend; mark assumptions explicitly if you must add any.

## Step 4 — Generate the Excel
Write the output into the delivery folder returned by `workflow.py delivery-dir` (the same folder
`collect_assets.py` archived the assets into), never into the skill folder and never into a path
you built by hand.
```bash
python <skill>/scripts/build_requirement.py \
  --template <DATA_HOME>/templates/<name>.xlsx \
  --data <path-to-json-of-field-values> \
  --out <DELIVERY_DIR>/<DELIVERY_NAME>.xlsx \
  [--image <archived reference image>]
```
- Pass the polished field values as JSON (key = template field label, value = content). Labels match
  whitespace-insensitively, so a template label wrapped as `Reference\nPicture` is filled by the key
  `"Reference Picture"`. Run `--inspect` first if unsure — it prints a copy-ready key list.
- **Read the script's `[warn]` output.** `matched no template label` means a mistyped key (its value
  lands appended at the end, not in its row) — fix the key and re-run. Long bodies no longer need
  a warning: the script inserts rows automatically and splits the text at numbered-section
  boundaries, preserving it verbatim while every row stays inside Excel's 409.5pt limit. A
  clamped-row warning now only appears with `--no-expand-long-cells` (or for one unsplittable
  paragraph). `--col-width-b <n>` overrides column B's width for a wider reading column.
- **Never shorten the brief to make the layout fit.** Write the full professional requirement —
  adjusting row height / column width / row count is the script's job, not the writer's.
- **Readability is part of the layout.** Long / multi-line values in column B are top-left aligned
  with a small indent (short values stay centred), at 1.7x line pitch plus 12pt cell padding; the
  column-A label is vertically merged across every row created by splitting a long body. If a
  delivered sheet ever shows a centred wall of text or a stack of empty label cells, regenerate
  with `build_requirement.py` — don't hand-patch individual cells. `--no-merge-labels` is the
  escape hatch if a template genuinely needs unmerged labels.
- The script fills the template, **preserving all of its formatting (incl. fonts)**, growing row
  heights only where wrapped text needs it, and writes to the path given in `--out`.
- `--image` embeds the reference image into the Reference/Picture row (scaled to fit column B and the
  row height). Use `--image-row N` if the template's layout differs.
- Without a template, the workflow gate blocks this stage: complete template first
  (`make_template.py --source <real brief>`, or `--blank` for a neutral skeleton). The script's
  no-template two-column sheet is a low-level fallback, not a path the workflow may take.

## Editing an already-generated doc later

**WorkBuddy**: when the user asks to revise a field in a doc this skill already generated, and that
file is open in the host's local preview (an `<active_document>`/`file_id` is injected), load
`workbuddy-office-routing` first, then use `workbuddy-local-office-edit` for a targeted cell write —
that keeps the live preview in sync and avoids re-embedding the image from scratch. Call
`edsdk.py schema <tool>` before any editing call; never guess the parameter shape.
Any other Agent: re-run `build_requirement.py` with the corrected values JSON to regenerate the
file (it preserves the template formatting and re-embeds the image).

Known quirk: row shift after a local editor opens an openpyxl-built file. The WPS/Tencent local
editor can silently split a wrapped two-line merged label (e.g. `Reference\nPicture`, one row in the
openpyxl template) into two separate rows the first time it opens/saves the file — pushing every
field below it down by one row. This is internally consistent (labels, values, and the embedded
image all shift together; nothing is mismatched or lost), but the row indices from the original
`--inspect` output go stale after the first round trip. **Before writing to any cell in such a doc,
re-read the current label column (column A) to find the live row index — don't trust the original
template's row numbers.**

## Step 4b — Run the delivery quality gate (mandatory)

```bash
python <skill>/scripts/verify_delivery.py --out-dir <DELIVERY_DIR> --values <values.json>
```

It re-opens the finished workbook and checks the manifest language, row heights, merged label
column, long-text alignment, reading-column width, verbatim field text, embedded image, leftover
placeholders and every relative asset path. Exit code 1 means at least one FAIL — fix and
regenerate, never present it. WARNs (typically reference audio not yet copied in) are not fatal but
must be listed for the designer; don't claim the delivery is complete while one is open.
See `references/excel_layout.md` for the full list of checks and how they are enforced.

## Step 5 — Present & confirm
Present the delivery as a package: `present_files` in WorkBuddy (the generated Excel **and**
`ASSETS.md`), full paths in any other Agent — so the designer sees the archived materials too.
Briefly note which template was used and pass on any WARN from the gate. Ask whether anything needs
adjusting.

**Then stop** unless the user wants AI-music prompts. If unsure, ask:
> "The requirement document is ready. Shall I turn it into AI-music prompts (Suno / Lyria / other)?"