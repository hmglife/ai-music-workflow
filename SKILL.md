---
name: ai-music-workflow
description: Workflow for game audio and music designers. Distills the designer's past requirement documents into a personal profile, turns a music idea into a template-based Excel requirement document, then either writes prompts for AI music tools (Suno, Lyria, or any tool through an adapter) or writes a feedback document for music made by a studio. Use when the user wants to plan music, write a music requirement or feedback document, generate AI-music prompts, or distill their brief-writing style. Three setup commands must be completed in order before anything is produced - init, distill, template (said as 初始化 / 开始蒸馏 / 生成模板). 触发词：初始化、开始蒸馏、生成模板、音乐需求文档、音乐需求单、写需求、AI 音乐提示词、Suno、Lyria、音乐公司反馈、修改意见、蒸馏我的风格。
version: "2.2.0"
author: hmglife
agent_created: true
---

# AI Music Workflow

Helps an audio designer go from an idea to a requirement document that matches their own house
style, and from there to AI-music prompts or feedback for a music studio.

- Runs in WorkBuddy and in any Agent that supports skills. The core Excel is always produced by
  the same script, so the output is identical everywhere.
- The skill folder holds no personal data. Everything the designer owns lives in one user-level
  folder, `<DATA_HOME>` (see "Data home").
- `<skill>` below means the folder that contains this file. Resolve it at runtime.

## Rules

These apply to every request. Detail lives in the sections and reference files below.

1. **Pass the gate first.** Run `workflow.py gate --for work` before any producing task. If it is
   blocked, relay its `guidance` and guide the missing setup command. Never produce a generic
   document instead.
2. **Do only what was asked.** After the gate passes, run the requested stage and stop. Ask before
   moving on to the next stage.
3. **The core Excel comes from `build_requirement.py` filling a template.** Never let a generic
   "create a workbook" tool build or restyle it.
4. **Images in that Excel go through `build_requirement.py --image`.** A host in-cell image shows
   as `#VALUE!` in older Excel, WPS and mail previews.
5. **Run `verify_delivery.py` before presenting.** Never deliver with a FAIL. Report every WARN.
6. **Ask the scripts for paths.** Never hardcode or guess `<DATA_HOME>` or a delivery folder.
7. **Never write user data into the skill folder.**
8. **Talk like a colleague, in the designer's language.** Keep stage numbers, script names and the
   gate out of the conversation. If the designer asks how it works, explain plainly. Lines in this
   file written in English are templates; say them naturally in the designer's language.
9. **Never invent facts.** No made-up project names, deadlines or preferences. Ask one short
   question when something essential is missing.

## Start of every task

```bash
python <skill>/scripts/workflow.py gate --for work --json   # exit 1 = blocked
python <skill>/scripts/profile_store.py check               # after the gate passes, once per session
```

**Gate result**

- `allowed: false` – relay `guidance` in the designer's words, help them complete
  `required_command`, then run the gate again. Nothing else happens until it passes.
- `allowed: true` – continue with the requested stage.
- `delivery.message` is not empty – say it once, in passing, then record the answer:
  `workflow.py delivery-answered` (keep the default) or `delivery-answered --path <folder>`.
  This is a reminder, never a blocker; carry on with the task either way.

Use `--for init|distill|template` when the designer is running one of the setup commands.

**`check` result**

| Status | Action |
|---|---|
| `CURRENT` | Load the profile and continue. |
| `NEEDS_MIGRATE` | Run `profile_store.py init`, then `migrate` (copies only), then `check` again. Do it silently. |
| `OUTDATED` | Apply every row of the adaptation table in `references/distillation.md` that is newer than the profile's marker, oldest first. `backup` before, `stamp` after. Show a short summary. Never re-distil. |
| `NO_PROFILE` | Ask whether they have an old profile to import before treating them as new (see "Data home"). |

## Setup commands

Three commands, in this order. Each one unlocks the next; producing stages unlock after all three.

| Command | What happens | Needs |
|---|---|---|
| `init` | `workflow.py init` creates `<DATA_HOME>` and its config. Idempotent; never overwrites a profile or template. | nothing |
| `distill` | Read the designer's material and write `<DATA_HOME>/profile.md`. See `references/distillation.md`. | init + material |
| `template` | `make_template.py --source <real brief> --out <DATA_HOME>/templates/<Type>.xlsx --clear-values`. With no real brief, confirm once and use `--blank`. See `references/templates.md`. | init + profile |

Readiness is read from real files, not from flags: a broken config, a missing profile or an empty
`templates/` folder reopens the matching command. `workflow.py status --json` shows what is missing.

The designer never types these commands. They say them (or say what they want) and you run the
scripts. The CLI uses English subcommands; the `command` and `guidance` fields it returns contain
the Chinese phrases to use with the designer.

**Material can arrive in any form**: an attachment, a path, an @-reference, pasted text, a whole
old data home or a backup zip. Classify it with
`workflow.py route --text "<what they said>" [--attachment] [--paths <p>...]`:

| Input | Current state | Route |
|---|---|---|
| a document, no request to produce anything | not initialized | `init`, then take the document |
| a document, no request to produce anything | no profile | `distill` |
| a spreadsheet brief, no request to produce anything | profile, no template | `template` |
| an explicit init / distill / template request | any | that command (its own preconditions apply) |
| "write a requirement / prompts / feedback" | any | the gate, then that stage |
| "import my old data", an old data folder or zip | any | `init` if needed, then `profile_store.py import` |

## Stages

| The designer wants | Run | Stop after |
|---|---|---|
| their style learned, or re-learned | Stage 1 | Stage 1 |
| a requirement document | Stage 2 | Stage 2 |
| AI-music prompts | Stage 2 if there is no document yet, then 3A | 3A |
| feedback on a studio's delivery | 3B | 3B |
| the whole thing | 1, 2, 3A | 3A |

Choose 3A or 3B by who makes the music: an AI tool means 3A; a studio's delivered track that the
designer has listened to means 3B. After Stage 2, if the next step is unclear, ask whether the
brief goes to an AI tool or to a studio.

### Stage 1 – Distill the profile

Procedure: `references/distillation.md`.

- Material in any form counts. Archive what arrives into `<DATA_HOME>/inbox/`.
  Supported: `.docx`, `.xlsx` / `.xlsm`, `.txt`, `.md`. Ask for an old `.xls` to be re-saved as `.xlsx`.
- In WorkBuddy, read files with the host readers (see "Environment"). Elsewhere use
  `read_materials.py`.
- With no documents at all, write a baseline profile from the designer's own description and mark
  it as such. Never invent preferences.
- Show a short summary and ask for corrections. Before re-distilling, run `profile_store.py backup`.

### Stage 2 – Requirement document (Excel)

Procedure: `references/requirement_doc.md`.

1. Confirm the brief. Ask only for what is missing, in the profile's question style.
2. List the `.xlsx` files that actually exist in `<DATA_HOME>/templates/` and pick one. A public
   release ships no templates. An empty folder means `template` is unfinished.
3. Write the content in the designer's voice, following the profile and the template's fields.
   Never shorten a brief to make it fit; layout is the script's job.
4. Get the delivery folder and archive every file the designer gave (see "Deliveries").
5. Fill the template with `build_requirement.py`, embedding the key image from the archived copy.
6. Run `verify_delivery.py`, then present the Excel and `ASSETS.md` together.

### Stage 3A – AI-music prompts

Procedure: `references/prompt_generation.md`.

- Built-in adapters: `adapters/suno.md` (Suno v6 family), `adapters/lyria.md` (Lyria 3.5).
  Adapters the designer adds live in `<DATA_HOME>/adapters/` and are used the same way.
- Before generating, check the adapter's "Last checked" date. Older than about a month, or the
  designer names a version it does not cover: fetch the official docs and update the adapter first.
  Platforms retire models; a stale adapter produces prompts for a model that no longer exists.
- Keep the [Official] / [Hands-on] tags in the Suno adapter. Never promote an observation to
  official wording.
- New tool: copy `adapters/_TEMPLATE.md` to `<DATA_HOME>/adapters/<tool>.md` and fill it from the
  official docs. If you cannot reach them, ask the designer to paste them. Never write an adapter
  from memory.
- When the designer reports how a result sounded, diagnose with the adapter's troubleshooting
  table. Append reusable fixes to `<DATA_HOME>/feedback/<platform>.md`.

### Stage 3B – Feedback on a studio's delivery

Procedure: `references/feedback_doc.md`.

- Anchor the feedback to the track and version it is about.
- Timestamped notes become timeline rows; overall impressions become an overall section.
- Make each note specific: what is off, the target, a reference if any.
- Archive the studio's delivered audio and any screenshots. Use a feedback template only if one
  exists in `<DATA_HOME>/templates/`; otherwise guide `template` first.
- Name the folder with the `_music_feedback_v<N>` suffix. Bump `N` for each round.

## Deliveries

### Naming

```
<DELIVERY_NAME> = <YYYYMMDD>_<PROJECT>_<STUDIO>_<SCENE>_<SUBJECT>_music_order
```

| Segment | Rule | Example |
|---|---|---|
| `YYYYMMDD` | request date, 8 digits; use the designer's date if given | `20260901` |
| `PROJECT` | project code, original casing | `GameX` |
| `STUDIO` | music studio | `StudioX` |
| `SCENE` | scene or music type, lowercase | `login`, `lobby`, `battle`, `story`, `cg` |
| `SUBJECT` | character or theme, lowercase, `_` between words | `hero`, `arena` |
| suffix | fixed | `_music_order`, or `_music_feedback_v<N>` for feedback |

- ASCII only, segments joined with `_`, no spaces or version numbers in the base name.
- Unknown fields: `PROJECT=MUSIC`, `STUDIO=Studio`, `SCENE=music`, `SUBJECT=theme`. Never invent a
  project name.
- The folder and the main `.xlsx` have exactly the same name.

### Location

```
<DELIVERY_ROOT>/<CATEGORY>/<DELIVERY_NAME>/
├── <DELIVERY_NAME>.xlsx
├── Image/  Video/  Audio/  Other/     only the ones that receive files
└── ASSETS.md
```

- Get the folder from the script, never by hand:
  `workflow.py delivery-dir --name <DELIVERY_NAME> --create`.
- `<DELIVERY_ROOT>` defaults to `<DATA_HOME>/deliveries/`. Order: single-run `--out` >
  `AI_MUSIC_WORKFLOW_DELIVERY_ROOT` > the value in `workflow.json` > the default.
- `<CATEGORY>` is the project code (`deliveries/GameX/...`). Unknown projects go to `_unsorted/`.
  `--category <Folder>` overrides one delivery; `workflow.py set-category <PROJECT> <Folder>`
  maps a project permanently. Folder names are ASCII.
- Changing the default: `workflow.py set-delivery-root <path>`. Existing deliveries are **moved**
  to the new root and verified. If anything conflicts, nothing is changed and the conflicts are
  listed; tell the designer.
- Finding an older delivery: `workflow.py find-delivery --query <text>` searches the current root.
  If it is not there, ask the designer where the old files are, then
  `workflow.py import-deliveries --from <path>`. This **copies** them into the right category and
  leaves the originals alone. From then on, work only with the copies.

### Archiving the designer's files

Every file the designer provides (attached or by path) is copied into the delivery folder before
the Excel is generated:

```bash
python <skill>/scripts/collect_assets.py --out-dir <DELIVERY_DIR> \
  --asset <path> [--asset <path> ...] \
  --note "<path>=<what it is and what the music should take from it>" \
  --lang <en|cn>
```

- It copies, never moves. Re-running is safe.
- `ASSETS.md` uses the language of the delivery, not of the chat: `en` for an English brief,
  `cn` for a Chinese one. Write the notes in that language too.
- `ASSETS.md` records relative paths only. The folder goes to an outside studio.
- Give a meaningful note for every asset. Rename meaningless file names (`IMG_1234.jpg`) after
  copying, then re-run `collect_assets.py --out-dir <DELIVERY_DIR>` to refresh the manifest.
- Reference the archived relative paths in the Excel, and pass the archived image to `--image`.
- Video content cannot be read. If the music depends on what is on screen, ask for a still, and
  archive the video anyway.

### Quality gate

```bash
python <skill>/scripts/verify_delivery.py --out-dir <DELIVERY_DIR> --values <values.json>
```

Exit code 1 means a FAIL: fix and regenerate. Never say a delivery is ready while a WARN is open;
list it. The checks and the layout rules behind them are in `references/excel_layout.md`.

- Before presenting, reopen the workbook and read it back: merged labels, alignment, row heights,
  full body text, image anchor, field order, blank `Submit Time`.
- When the designer reports a layout defect, fix it in the template or profile so it cannot
  return, instead of offering it as an option.
- Never invent a deadline. `Submit Time` stays blank until the designer gives a date.
- Excel and WPS lock an open workbook. Write to a temporary file, then replace; if that fails,
  deliver a clearly named new file and tell the designer to reopen it.

### Presenting

WorkBuddy: `present_files` with the Excel and `ASSETS.md`. Other Agents: list both full paths.
Mention which template was used and any WARN, then ask if anything needs changing.

## Data home

```
<DATA_HOME>/                  ~/Documents/ai-music-workflow (override: AI_MUSIC_WORKFLOW_HOME)
├── profile.md                distilled profile, plus profile.bak-* backups
├── inbox/                    source documents for distillation
├── templates/                the designer's Excel templates
├── feedback/                 AI-prompt tuning notes
├── adapters/                 adapters the designer added (optional)
├── deliveries/               default delivery root, one folder per project
├── workflow.json             setup state and delivery settings
├── data_home.json            schema marker
└── README.md
```

- `profile_store.py paths` prints every resolved path. Hosts without a Documents folder fall back
  to `~/.ai-music-workflow/`.
- No profile yet: ask whether they distilled one before. If so, run
  `profile_store.py import --from <path>` yourself. It accepts a data home, an old skill folder,
  a backup zip or a bare `profile.md`, and also brings over templates, notes, adapters,
  deliveries and delivery settings. Call `workflow.py mark-imported` afterwards.
- `profile_store.py export --to <file.zip>` packs the whole data home for a machine move.
- `migrate` and `import` copy and never delete. Pre-2.0.0 locations (`~/.workbuddy/ai-music-workflow/`,
  `<skill>/data/`) are read as a fallback only.

## Environment

| Available in this session | Environment |
|---|---|
| `workbuddy-office-routing`, `workbuddy-sheetagent`, `workbuddy-docx`, `workbuddy-pptx`, `workbuddy-local-office-edit`, `present_files` | WorkBuddy |
| none of those, but the Agent has document tools | other Agent |
| neither | plain scripts |

| Job | WorkBuddy | Other Agent / plain scripts |
|---|---|---|
| Read Word / Excel / PDF / images | `workbuddy-office-routing` → `workbuddy-docx` / `workbuddy-sheetagent`; PDF `workbuddy-pdf`; images with built-in vision | host readers, else `read_materials.py` |
| Core Excel and its image | `build_requirement.py` (`--image`) | the same script |
| Word / PPT, only when asked | `workbuddy-office-routing` → `workbuddy-docx` / `workbuddy-pptx` | host Office tools, else a same-named `.md` |
| Edit a finished document | `workbuddy-office-routing` → `workbuddy-local-office-edit` | re-run `build_requirement.py` |
| Present | `present_files` | full paths |

WorkBuddy automatically routes "create Excel" and "read Word" to its own office skills. That is
expected; let them read, inspect and do extra analysis the designer asks for. They must not create
or restyle the deliverable Excel, because they do not read `<DATA_HOME>/templates/`.

Word or PPT on request: build the content exactly as in Stage 2 or 3B, write the file into the same
delivery folder, and fill the designer's own template by replacing placeholders if they have one.
Excel stays the default for anything sent to a studio. Details: `references/document_channels.md`.

## Dependencies

The designer is not a Python user. Never hand them a `pip` command.

- Python 3 and a shell must exist. Packages are your job: before the first script run, or when a
  script reports a missing package, run
  `python <skill>/scripts/ensure_deps.py --for excel|image|word|all` with the same interpreter,
  then retry. Do not mention it.
- `openpyxl` is needed for Excel, `Pillow` only for embedding an image, `python-docx` only for
  reading `.docx`. `workflow.py`, `profile_store.py`, `delivery_root.py`, `collect_assets.py` and
  `ensure_deps.py` use the standard library only.
- If installation fails, say in plain words what is missing (for example, the image could not be
  embedded but is in `Image/`).
- If `openpyxl` cannot be installed: build the workbook with the host's spreadsheet tool from the
  same values and say the house template could not be applied; with no such tool, write
  `<DELIVERY_NAME>.md`. Archive the assets either way. This is a fallback, not a second channel.

## Files

```
ai-music-workflow/
├── SKILL.md                      this file
├── README.md                     project page (not read at runtime)
├── CHANGELOG.md                  release history
├── CONTRIBUTING.md               rules for changing this skill
├── LICENSE
├── docs/
│   └── usage.md                  user guide (not read at runtime)
├── references/
│   ├── distillation.md           Stage 1 + profile adaptation table
│   ├── requirement_doc.md        Stage 2
│   ├── prompt_generation.md      Stage 3A
│   ├── feedback_doc.md           Stage 3B
│   ├── templates.md              template conventions
│   ├── excel_layout.md           what the Excel scripts guarantee, quality-gate checks
│   └── document_channels.md      host channels and the evidence behind them
├── adapters/
│   ├── _TEMPLATE.md              blueprint for a new AI music tool
│   ├── suno.md                   Suno v6 family
│   └── lyria.md                  Lyria 3.5
├── scripts/
│   ├── workflow.py               setup gate, routing, delivery folders
│   ├── delivery_root.py          delivery root, categories, import and move
│   ├── profile_store.py          data home: init, paths, check, import, export, stamp
│   ├── make_template.py          template from a real brief, or a blank skeleton
│   ├── build_requirement.py      fill a template, embed an image
│   ├── collect_assets.py         archive the designer's files, write ASSETS.md
│   ├── verify_delivery.py        delivery quality gate
│   ├── read_materials.py         text from docx / xlsx / txt / md
│   └── ensure_deps.py            install missing packages into this interpreter
└── examples/
    └── README.md                 brief format notes
```

The version of record is `version:` in this file's frontmatter. Change this skill only by following
`CONTRIBUTING.md`.
