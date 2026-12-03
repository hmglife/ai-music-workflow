---
name: ai-music-workflow
description: A complete workflow for audio/music designers. It (1) distills the designer's own past requirement docs into a reusable personal profile (working style + aesthetic + how they write briefs), (2) turns a new music idea into a polished, template-conformant Excel requirement document, and (3) takes that requirement forward two ways — either generate accurate prompts for AI music tools (Suno, Lyria, or any new tool via a pluggable adapter) and tune them by feedback, OR, when the music is produced by a professional music studio instead of AI, write a structured feedback document (Excel) after the designer listens to the studio's delivery. Use when the user wants to plan music, write a music requirement document, generate AI-music prompts, or write a feedback document on a studio's music. Three fixed commands (init, distill, template) must be completed in order before any producing task; a workflow gate enforces this. Chinese utterances for these commands are 初始化 / 开始蒸馏 / 生成模板. 触发词：初始化、开始蒸馏、生成模板、音乐需求文档、音乐需求单、写需求、AI 音乐提示词、Suno、Lyria、音乐公司反馈、修改意见、蒸馏我的风格。
agent_created: true
author: hmglife
version: "2.1.1"
---

## Preflight — hard rules at a glance

This skill runs in **WorkBuddy** and in any Skill-capable Agent (e.g. Google Antigravity).
Detect the environment first, then follow the routing table. **The core Excel is produced by the
same script in every environment.**

### 0. Three fixed commands (complete in order before any work)
**`init` → `distill` → `template`** (the Chinese utterances are listed in the frontmatter
description). Every producing task — requirement doc, prompts, feedback doc, asset archiving — is
blocked until all three exist. Guide the missing command first; never skip ahead or substitute a
generic document.

| Command | What it does | Precondition |
|---|---|---|
| `init` | create `<DATA_HOME>` and its config (`data_home.json` + `workflow.json` + `inbox/`, `templates/`, `feedback/` + README) | none; idempotent, never overwrites a profile or template |
| `distill` | produce `profile.md` from material supplied in any form | initialized + material |
| `template` | build a template from a real past brief; `--blank` builds a neutral skeleton | initialized + profile |

CLI subcommands: `python scripts/workflow.py init|status|gate|route`. The `command`,
`required_command` and `guidance` values it returns contain the Chinese utterances to say
to the designer. **Readiness comes from real files**,
never from a "done" flag: a broken config, a missing profile or an empty template folder re-opens
the matching command. Material may arrive as an attachment, a path, pasted text, an @-reference or
a whole old data home; `route` maps it onto the command the designer is actually doing.
`<DATA_HOME> = ~/Documents/ai-music-workflow` (override with `AI_MUSIC_WORKFLOW_HOME`); resolve it
with `profile_store.py paths`, never hardcode. Hosts without a Documents folder fall back to
`~/.ai-music-workflow/`. The skill folder contains zero personal data.

### 1. Detect the environment
| Available in this session | Environment | Document channel |
|---|---|---|
| `workbuddy-office-routing` / `workbuddy-sheetagent` / `workbuddy-docx` / `workbuddy-pptx` / `workbuddy-local-office-edit` / `present_files` | WorkBuddy | use the WorkBuddy column of table 2 |
| none of those, but the Agent has its own document / Office tools | other Agent | use that Agent's readers and Word/PPT tools |
| neither | plain script environment | `scripts/` only; Word/PPT degrades to Markdown |

### 2. Channel routing (do not mix these up)
| Work | WorkBuddy | Other Agent / plain script |
|---|---|---|
| **Read** existing Word / Excel / PDF / images (distillation, reading a brief or studio feedback) | prefer built-ins: `workbuddy-office-routing` for Word/Excel, `workbuddy-sheetagent` for sheets, `workbuddy-docx` for Word, `workbuddy-pdf` for PDF, built-in vision for images | host readers; otherwise `scripts/read_materials.py` |
| **Generate the core Excel** (requirement / feedback doc) | **always `scripts/build_requirement.py` filling a template** | **always the same script** |
| **Reference image inside that Excel** | **always `build_requirement.py --image`** | **always the same flag** |
| Generate **Word / PPT** (only when asked) | `workbuddy-office-routing` → `workbuddy-docx` / `workbuddy-pptx`; editing uses `workbuddy-local-office-edit` | the host's Office tools; otherwise write a same-named `.md` and say so |
| Modify a generated document | `workbuddy-office-routing` → `workbuddy-local-office-edit` (edit cells, keep the preview in sync) | re-run `build_requirement.py` |
| Present the delivery | `present_files` (Excel + `ASSETS.md` together) | list the delivery folder's full path |

**Living with WorkBuddy's forced routing**: WorkBuddy auto-triggers `workbuddy-sheetagent` /
`workbuddy-office-routing` for "create Excel / read Word". That is expected — **do not fight or
disable it**. Let it handle **reading, checking and any extra data work the designer asks for**;
but **never let it create or re-lay-out the deliverable Excel from scratch** — a generic generator
does not read `<DATA_HOME>/templates/` and would drop the house font, row heights, column widths
and image compatibility. The core Excel comes only from the script.

### 3. Four rules that must not be broken
1. **The core Excel is always produced by filling a template** (`build_requirement.py`); any generic
   "create a workbook" generator destroys the layout.
2. **Excel images go only through `--image`**; a host in-cell image shows as `#VALUE!` in older
   Excel, WPS and mail previews.
3. **The gate outranks "do only the step the user asked for"**: every producing request passes the
   gate first; if a fixed command is missing, guide that command. Once the gate allows it, do only
   the requested step and stop; present the Excel together with `ASSETS.md`.
4. **Run `scripts/verify_delivery.py` before presenting**: never deliver with a single FAIL, and
   report every WARN honestly (especially reference audio still to be copied). See
   "Delivery quality gate".

### 4. Delivery naming (copy the formula, do not invent one)
`<DELIVERY_ROOT>/<DELIVERY_NAME>/<DELIVERY_NAME>.xlsx`
`<DELIVERY_NAME> = <YYYYMMDD>_<PROJECT>_<STUDIO>_<SCENE>_<SUBJECT>_music_order`
(feedback docs end in `_music_feedback_v<N>`). Full rules: "Output location & naming".

### 5. Pass the gate at the start of every task (mandatory)
```bash
python scripts/workflow.py status --json      # what is missing
python scripts/workflow.py gate --for work    # run before any producing task; exit 1 = blocked
```
When `allowed=false`, **only guide**: relay `guidance` verbatim, wait for the designer to complete
`required_command`, then re-run the gate. Never use the default two-column sheet to "produce
something now" while the profile or a template is missing.
`--for init|distill|template` checks the preconditions of those three commands themselves;
`route --text "..." --attachment --paths <...>` maps natural language / attachments / paths onto
the command the designer is doing.

### 6. Profile version and template state
After the gate passes, run `profile_store.py check` once: for `OUTDATED` apply every adaptation row
in order (`backup` first, then `stamp`); for `NEEDS_MIGRATE` silently run `init` + `migrate`
(copy only, never delete). Templates are the `.xlsx` files that actually exist in
`<DATA_HOME>/templates/`; **an empty folder is not a normal state — it means `template` is
unfinished**, so go back to section 5 and guide it.

> Sections below and `references/*.md` are detail to read as needed; the table above is mandatory.

---

# AI Music Workflow

A reusable workflow built for **audio / music designers**. It learns one designer's
personal style once, then helps them go from a raw idea → a clean requirement document →
accurate AI-music prompts on any platform.

This skill is designed to be **packaged and shared** with other audio designers, and to run in
WorkBuddy as well as in any other Skill-capable Agent. **The skill folder contains zero personal
data**: the distilled profile, source documents, private templates and tuning notes all live in one
user-owned folder (`<DATA_HOME>`, see the rule card above). Deliverables go to the user's workspace,
not into the skill folder and not into the data home.

---

## How to talk to the user (keep the machinery invisible)

The internal structure (stage numbers like "Stage 3B", the workflow gate, adapters, scripts,
feedback files) is **for you, not for the user**. To the audio designer it should feel like a
natural, capable collaborator — not a state machine narrating its own steps.

- **Never expose internal labels.** Don't say "Stage 3B", "moving to stage two", "triggering the
  profile gate" or "calling build_requirement.py". Just do the work and talk about it in human terms
  (e.g. "Got it — you listened to the studio's delivery and want a feedback document. Let me confirm
  two things and I'll put it together.").
- **Don't announce mechanics.** No "I'll check whether profile.md exists"; instead, if you haven't
  learned their style yet, say it naturally: "I'm not familiar with your writing yet. A few of your
  past briefs would help me match your style."
- **Speak the designer's language.** Every line addressed to the designer must be in their own
  language (Chinese for the shipped profile). The quoted English lines in this file are templates,
  not literal output — render them naturally in the designer's language.
- **Ask like a colleague, not a form.** Confirm the few things you genuinely need, in their language,
  without listing your internal checklist.
- **Stay results-first.** Lead with what you produced or need; keep any process talk to a minimum.
- It's fine to be transparent if the user *asks* how it works — then explain plainly. By default,
  keep it seamless.

---

## Setup chain, then the stages

**Three fixed commands gate every producing stage.** A clean install has no config, no profile
and no templates; the skill must not produce anything until all three exist.

```
init → distill → template → [ Stage 2 / 3A / 3B may start ]
```

| Command | What the agent does |
|---|---|
| init | `python scripts/workflow.py init` (idempotent, creates `<DATA_HOME>` + `workflow.json`); for a machine move use `profile_store.py import --from <path>` instead |
| distill | read whatever material the designer handed over (files, paths, pasted text, or — with no documents — their spoken habits, producing a clearly marked baseline profile), write `<DATA_HOME>/profile.md`, show a summary and ask for corrections |
| template | `make_template.py --source <real brief> --out <DATA_HOME>/templates/<Type>.xlsx --clear-values`; with no real document, `--blank` builds a neutral skeleton after confirming |

Call `python scripts/workflow.py gate --for work` before Stage 2 / 3A / 3B. Exit code 1 means
BLOCKED: relay its `guidance` verbatim, complete the named command, then re-run the gate. There is
no "generic output is fine for now" exception.

**Materials can arrive in any form** — an attachment, a pasted path, an @-reference, pasted
text, a whole old data home, or a backup zip. Classify the action with
`python scripts/workflow.py route --text "<utterance>" [--attachment] [--paths <p>...]`;
it uses the CURRENT state as the tie-breaker:

| What arrived / was said | Current state | Route to |
|---|---|---|
| any document, no producing verb | not initialized | init (then receive it) |
| any document, no producing verb | initialized, no profile | distill (distillation input) |
| a spreadsheet brief, no producing verb | profile exists, no template | template (template source) |
| init / distill / template | any | that command (its own preconditions still apply) |
| "write a requirement / generate prompts / write feedback" | any | gate → that stage, or the missing command |
| "import my old data / take over this backup" | any | `init` + `import` (a migration, not a re-distillation) |


```
Stage 1  Distill profile   →  Stage 2  Requirement doc  →  Stage 3  Take it forward
  (learn the designer)         (idea → Excel)               ├─ 3A  AI-music prompts (Suno / Lyria / …)
                                                            └─ 3B  Feedback doc (studio-produced music → Excel)
```

Stage 3 has **two branches** depending on who makes the music:
- **3A — AI tools**: generate platform-accurate prompts and tune them by feedback.
- **3B — Professional studio**: the requirement is sent to a music studio (not AI); after the
  designer listens to the studio's delivery, write a structured **feedback document** (Excel).

**CRITICAL — after the gate passes, do only what the user asked.** Read the user's request and decide the target:

| User intent | Run | Then stop after |
|---|---|---|
| "learn my style / distil my documents / re-distil" | Stage 1 | Stage 1 |
| "write a requirement doc / turn this into Excel" | gate → Stage 2 | **Stage 2** |
| "generate Suno/Lyria prompts / how do I make this into music" | gate → (Stage 2 if no doc) → **3A** | Stage 3A |
| "I listened to the studio's delivery, write feedback / revision notes" | gate → **3B** | Stage 3B |
| "run the whole thing" | 1 → 2 → 3A | Stage 3A |

Distinguish 3A vs 3B by **who produced the music**: AI tool → 3A; a human studio's delivered file
that the designer has listened to → 3B. If the request is for feedback / revision notes about a
studio's finished track (not an AI prompt result), go to **3B**.

Do **not** silently continue past what was asked. After Stage 2, if unsure, ask:
"The requirement document is ready. Shall I turn it into AI prompts, or is this one going to a music studio so I can help with feedback later?"

---

## Dependencies: handle them yourself, never make the designer install anything

A **Python 3 interpreter and a shell must exist** (provided by the system or the host Agent); this section
is about Python *packages*, not about installing Python itself. The user of this skill is an
**audio designer, not a Python user**. "Run `pip install openpyxl`" is a
wall at step one, and it is also frequently the *wrong* instruction: the interpreter running these
scripts is often a host-managed one, so whatever `pip` resolves to in the designer's own shell may
install into a different environment and leave the error in place.

So dependency management is **your job, silently**:

1. Before the first script run of a session (or the moment a script reports a missing dependency),
   run the installer with **the same interpreter you use for the other scripts**:
   ```bash
   python <skill>/scripts/ensure_deps.py --for excel   # or: image | word | all
   ```
   It installs into `sys.executable`, skips what is already present, and is safe to re-run.
2. Then retry the original command. Do not report the missing-dependency step to the designer at
   all — it is plumbing, and narrating it just makes the tool feel fragile.
3. **If installation genuinely fails** (no pip, no network, locked-down environment), do not relay
   the raw pip command as a to-do. Say in plain language what is degraded and offer the path
   forward — e.g. "The reference image could not be embedded this time; the rest of the document is fine and I put the image in the delivery folder's Image/."
   (a missing `Pillow` only costs the embedded image; the document itself still generates).
4. **If `openpyxl` itself cannot be installed, do not abort the delivery.** This is the one
   environment-dependent failure: the script cannot run. Degrade in this order —
   a. WorkBuddy → let `workbuddy-sheetagent` build the workbook from the same field values; any
      other Agent → use its own spreadsheet tool. Say plainly that the house template
      (font / row heights) could not be inherited this time.
   b. No host spreadsheet tool either → write `<DELIVERY_NAME>.md` with the same fields into the
      delivery folder and say Excel could not be produced in this environment.
   c. Either way, still archive the assets and refresh `ASSETS.md`; never leave the designer with
      nothing, and never pretend the template was used.

   This fallback is a **degraded path, not an alternative channel**: whenever the script runs, the
   core Excel comes from the script.

Only `openpyxl` is close to always-needed. `Pillow` matters only when embedding a reference
picture, and `python-docx` only when distilling from `.docx` source documents —
`collect_assets.py`, `profile_store.py`, `workflow.py`, `ensure_deps.py` and
`package_skill.py` are standard-library only and always work.

---

## Always do this first: workflow gate, then profile gate

At the start of **any** task, run the workflow gate first, then the data-home check. **Never
guess a path** — the scripts are the only source of truth:

```bash
python <skill>/scripts/workflow.py gate --for work   # exit 1 = BLOCKED, relay its guidance
python <skill>/scripts/workflow.py status --json     # prerequisites: init / profile / templates
python <skill>/scripts/profile_store.py check        # schema + legacy + profile version
python <skill>/scripts/profile_store.py paths        # every path the skill uses
python <skill>/scripts/profile_store.py path         # the active profile, or exit 1
```
Use `--for init|distill|template` when the user is doing one of the three setup commands, and
`workflow.py route` when their input is a document, a path or free-form speech.

**All user data lives in ONE folder** — `<DATA_HOME>`, resolved at runtime by
`profile_store.py paths` (default `~/Documents/ai-music-workflow`, overridable with
`AI_MUSIC_WORKFLOW_HOME`):

```
<DATA_HOME>/
├── profile.md          distilled profile + profile.bak-* automatic backups
├── inbox/              past requirement documents for distillation
├── templates/          the designer's own Excel templates
├── feedback/           AI-prompt tuning notes
├── data_home.json      schema/version marker
└── README.md           what this folder is / how to back it up
```

The skill folder contains **zero personal data** — replacing or deleting it cannot hurt the
designer. Pre-2.0.0 locations (`~/.workbuddy/ai-music-workflow/` and `<skill>/data/`) are still
**read** as a fallback and are migration sources, never write targets.

### Handle `check`'s status

| Status | What to do |
|---|---|
| `CURRENT` | Load the profile and continue. |
| `NEEDS_MIGRATE` | Run `profile_store.py init` then `migrate` (copies legacy data, deletes nothing), then re-run `check`. Do this silently — it is plumbing. |
| `OUTDATED` | Apply **every table row newer than the profile's marker** (all rows for an unmarked legacy profile), in ascending order. A later "no content change" row never cancels an earlier row's required edit. Revise only the sections each row lists; `backup` → write → `stamp`. Show a short summary. Never re-distil, never touch voice / aesthetics / fields / confirmed decisions. |
| `NO_PROFILE` | Guide the distill command (or import an old data home). |

`check` also verifies the data home's `schema_version`: a bump means `init` (idempotent, refreshes
the structure) — **not** a rewrite of the designer's files. `stamp` writes a
`_Skill version: X.Y.Z_` marker near the top of the profile and auto-backs up the previous copy.

**If no profile exists** → **ask before assuming they're a new user.** It usually means they
upgraded or changed machines:

> "I don't have your profile yet. Have you distilled one before? If so, give me the path to the old
> data folder (or a backup zip) and I'll import it in one pass — no re-distillation needed."

Run the import yourself — a whole data home, an old skill folder, an extracted backup, a bare
`profile.md`, or a `.zip` all work:
```bash
python <skill>/scripts/profile_store.py import --from "<whatever path they gave>"
```
Then show a short summary of what was imported so they can verify it. For a machine move,
`export --to <backup.zip>` packs the whole data home into one file.

**If they're genuinely new** → guide distill (`references/distillation.md`):
> "The directory is ready but I still need your profile. Send past briefs, give me a path, paste a
> few paragraphs, or point me at a folder — then say `distill`."

There is no trivial-request exception: the gate applies to every producing task. A missing
config, profile or template is always resolved by guiding the matching fixed command first.

### Rules you must not break

- **Run the workflow gate before any producing task**; never substitute a generic document for a
  missing profile or template.
- **Always write to `<DATA_HOME>`**, never into the skill folder. `profile_store.py` resolves it.
- `migrate` / `import` **copy, never delete**. Old files are left where they were.
- Before re-distilling, run `backup`. Overwrites are auto-backed-up anyway.
- `status` prints every path, the live profile, the schema version and existing backups.
- Never re-distil just because a path looks unfamiliar, and never invent preferences.

> Resolve the **skill** folder at runtime (the directory containing this SKILL.md). `adapters/`,
> `scripts/`, `references/` are relative to it; **user data is not**.

---

## Output location & naming (important)

**Deliverables go to the user's current workspace, never into the skill folder.**

Match the designer's real archive: their existing deliveries look like this — the folder and the
document share **exactly the same name**:

```
音乐设计/
└── 20260901_GameX_StudioX_battle_arena_music_order/
    ├── 20260901_GameX_StudioX_battle_arena_music_order.xlsx
    ├── Image/   Video/   Audio/   ASSETS.md
```

### Name formula (copy it literally)

```
<DELIVERY_NAME> = <YYYYMMDD>_<PROJECT>_<STUDIO>_<SCENE>_<SUBJECT>_music_order
<DELIVERY_DIR>  = <DELIVERY_ROOT>/<DELIVERY_NAME>/
<DOC>           = <DELIVERY_DIR>/<DELIVERY_NAME>.xlsx
```

| Segment | Rule | Examples |
|---|---|---|
| `YYYYMMDD` | request date, 8 digits, no separators; use the designer's date if given | `20260901`, `20260908` |
| `PROJECT` | project code, keep its original casing | `GameX`, `ProjectY` |
| `STUDIO` | music studio, capitalised | `StudioX` |
| `SCENE` | scene / music type, lowercase | `login`, `lobby`, `battle`, `story`, `cg` |
| `SUBJECT` | character / theme, lowercase, `_` between words | `hero`, `rival`, `duo`, `arena` |
| suffix | fixed ending | `_music_order` |

- **Feedback doc**: the same segments, but end in `_music_feedback_v<N>`, e.g.
  `20260908_GameX_StudioX_login_hero_music_feedback_v1`.
- Join segments with `_` only; no spaces, non-ASCII characters or version numbers in the base name,
  and the date appears only at the front.
- When a field is genuinely unknown use `PROJECT=MUSIC`, `STUDIO=Studio`, `SCENE=music`,
  `SUBJECT=theme`; **never invent a project name** — ask one short question when key info is missing.
- The folder and the main `.xlsx` **must share the same name**.

### Delivery root

1. Look for the existing `音乐设计/` archive folder at the workspace root; if absent, check one level up.
2. If found, use it directly — **do not nest another `output/`**.
3. If neither exists, create `音乐设计/` at the workspace root; if the workspace is read-only, fall back to `<workspace>/output/`.
4. Resolve `<workspace>` at runtime; never hardcode it.

```
<DELIVERY_ROOT>/<DELIVERY_NAME>/
├── <DELIVERY_NAME>.xlsx   requirement / feedback document
├── Image/    concept art, key visuals, video stills
├── Video/    reference footage the designer sent
├── Audio/    temp tracks, voice memos, studio deliveries
├── Other/    pdf, zip, project files …
└── ASSETS.md manifest: what each file is + a note on why it matters
```

Only the kind folders that actually receive files are created — a delivery with one reference image
has `Image/` and nothing else.

**Asset file names** (inside those folders): keep a descriptive original name as-is
(`Reference Music.wav`, `Arena Scene Capture.mp4`). Rename meaningless ones (`IMG_1234.jpg`,
`audio_final_3.wav`) following the same archive's habits —
`20260901 Hero Login Motif Reference1.wav`, `Hero_Key_Visual.jpg`,
`Arena_Scene_Still.png`, `Reference Video.mp4`. Spaces or underscores are both fine; the name
must say what the file is and what it is for. `collect_assets.py` copies without renaming — rename
the copied file afterwards if needed, then re-run `collect_assets.py --out-dir <folder>` (no
`--asset`) to refresh `ASSETS.md`.

- **Always archive the designer's materials** with `scripts/collect_assets.py` — see
"Archiving the designer's materials" below. A delivery that references "that video" without
  shipping the video is incomplete.
- **All of the designer's files live in `<DATA_HOME>`**, never in the skill folder: private
  templates, inbox source documents, tuning notes and the distilled profile. If the data home is
  missing, run the init command (`scripts/workflow.py init`); for an older install, `migrate`. Deliverables
  (below) are a separate thing — they go to the user's workspace, not into the data home.
- This keeps the skill clean and portable for sharing, and puts results where the user expects them.

---

## Archiving the designer's materials (always do this)

Audio designers hand over more than text: concept art, a screen-recording of the cutscene, a temp
track, a voice memo humming the melody. Those originals must ship **with** the document.

Whenever the designer provides ANY file (image / video / audio / anything else) — attached, or as a
path they mention — copy it into the delivery folder:

```bash
python <skill>/scripts/collect_assets.py --out-dir <DELIVERY_DIR> \
  --asset <path> [--asset <path>...] \
  --note "<path>=<what it is / why it matters>" \
  --lang <en|cn>
```

Rules:
- Run it **before** generating the Excel, so the archived paths can be referenced inside the doc.
- Give a `--note` for every asset — describe *what it is and what the music should take from it*
("full CG recording, the 0:12 cut is a key sync point"), not just the file name. These notes become `ASSETS.md`.
- **`ASSETS.md` speaks the delivery language, not the designer's chat language.** `--lang en` for an
  English brief (StudioX), `--lang cn` for a domestic team; `auto` (default) reads the delivered
  workbook's sheet name, then the note language, and persists the choice. A Chinese manifest inside
  an English delivery is a defect, not a stylistic choice.
- Pass a folder to archive everything inside it recursively; files are sorted into
  `Image/` `Video/` `Audio/` `Other/` automatically (directly in the delivery folder — no extra
  nesting level).
- It **copies**, never moves — the designer's originals are untouched. Re-running is safe
  (identical files are skipped, earlier notes are preserved, and the deliverable document itself is
  never archived as an asset).
- **The manifest records relative paths only** — never the designer's absolute paths. The folder is
  handed to an outside studio; leaking the local directory layout would be a privacy leak.
- **Reference the archived relative paths inside the Excel** (e.g. `see Audio/temp_track.wav`,
  "recording at Video/xxx.mp4, 0:12 is a sync point") so the document and the assets are linked.
- For the Reference/Picture row, embed the image *and* keep it archived: pass the **archived** copy
  to `build_requirement.py --image Image/<file>`.
- Video files cannot be read for content — still ask for a still/screenshot when the musical intent
  depends on what's on screen, but archive the video itself regardless.
- Present the folder's key files at the end (the Excel + `ASSETS.md`), not just the Excel.

---

## Stage 1 — Distill the designer's profile

Goal: read the designer's existing requirement documents and produce a persistent profile capturing
their working style, aesthetic, and brief-writing habits.

Full procedure: **`references/distillation.md`**. Summary:
1. The init command must already have created the data home (`inbox/`, `templates/`,
   `feedback/`, `workflow.json`). Then list `<DATA_HOME>/inbox/` — resolve it with `profile_store.py paths`, never
   hardcode. Supported: `.docx`, `.xlsx`/`.xlsm`, `.txt`, `.md`; old binary `.xls` needs a re-save
   as `.xlsx`. Material handed over in the conversation (attachment, path, pasted text) counts too —
   archive it into `inbox/` first. With no historical documents at all, ask the designer to describe
   their brief-writing habits and write a **baseline profile** clearly marked as based on spoken
   input; it can be refreshed later with re-distil. Never invent preferences.
2. Extract text. In WorkBuddy, prefer its built-in readers (`workbuddy-office-routing` →
   `workbuddy-sheetagent` for sheets / `workbuddy-docx` for Word); otherwise use
   `scripts/read_materials.py`, which handles all the formats above and needs no host tools.
3. Analyze and write the profile to `<DATA_HOME>/profile.md` (the path printed by
   `profile_store.py paths`). **Never write user data into the skill folder.**
4. Show the user a short summary of what was learned and ask for corrections.

Re-distillation: if the user says "re-distil / update profile", run `scripts/profile_store.py backup`
first, then re-run and overwrite the profile.

**template is a fixed command, not an optional nicety.** The gate blocks all work until at least one
`.xlsx` exists in `<DATA_HOME>/templates/`. When the designer hands over a real brief (any format
of arrival), run `scripts/make_template.py --source <doc> --out
<DATA_HOME>/templates/<Type>.xlsx --clear-values` yourself — they never type the command; just
confirm which music type it maps to. With no historical document, confirm once and run
`scripts/make_template.py --blank --out <DATA_HOME>/templates/Standard.xlsx` to create a neutral
skeleton, then say it can be replaced later with their real house style.

---

## Stage 2 — Generate the requirement document (Excel)

Goal: take the designer's spoken/written idea, confirm it, professionally polish it in *their*
voice, and output a structured **Excel** that conforms to a chosen template.

Full procedure: **`references/requirement_doc.md`**. Summary:
1. **Confirm the brief.** Collect the core requirement; ask targeted questions for any gaps
   (project, scene/usage, mood, reference, length, structure, loop?, format/deliverable, deadline).
   Mirror the profile's question style; don't over-ask.
2. **Pick a template.** **List the `.xlsx` files that actually exist** in `<DATA_HOME>/templates/`.
   A public release ships **no templates at all** — a template carries one designer's house font
   and field habits. Never assume `CG.xlsx` / `Feedback.xlsx` exist. An empty folder means the
   template command is unfinished: the workflow gate has already blocked this stage, so guide that
   command (a real past document, or `--blank` after confirming) before picking a template.
   Never substitute the script's default two-column sheet. Different music types may later get
   their own templates.
3. **Polish.** Rewrite the requirement professionally, following the distilled profile for tone and
   the template for required fields. Improve layout/clarity even though the user isn't a doc expert.
   Filling a template **preserves its formatting and fonts automatically** — don't re-style.
4. **Reference materials.** The designer may attach reference images (concept art, a still from a
   reference video), reference footage, or a temp track. **Archive all of them** into the delivery
   folder with `collect_assets.py` (see "Archiving the designer's materials"), then reference the
   archived paths in the brief. Read images to inform the brief, and embed the key one into the
   Excel with `build_requirement.py --image <archived path>` (it goes into the Reference/Picture
   row, like the designer's real documents). Video content can't be read — ask for a still when the
   musical intent depends on what's on screen, but archive the video anyway.
5. **Generate Excel** with `scripts/build_requirement.py`, writing `<DELIVERY_NAME>.xlsx` into the
   **delivery folder in the current workspace** (see "Output location & naming") — NOT into the
   skill folder.
   - Run `--inspect` on the template first when unsure of the exact field labels; it now prints a
     ready-to-copy list of JSON keys.
   - Watch the script's `[warn]` lines: an unmatched key means a typo (the value gets appended at
     the end instead of landing in its row). A clamped-row warning now only appears with
     `--no-expand-long-cells` — long bodies are split automatically by default.
6. Present the delivery (Excel + `ASSETS.md`): in WorkBuddy use `present_files`; in any other
   Agent list both full paths. Ask if anything needs adjusting.

**Stop here unless the user wants prompts.**

---

## Stage 3 — Take the requirement forward (two branches)

Pick the branch by **who makes the music**:
- **3A — AI tools** (Suno / Lyria / …): generate prompts. See below.
- **3B — Professional studio**: after the designer listens to the studio's delivery, write a
  **feedback document** (Excel). Full procedure: **`references/feedback_doc.md`**. Summary:
  1. Identify the track it's about (link to the Stage-2 requirement if available).
  2. Collect the designer's reactions; ask for the music type (and whether they're giving
     **per-timestamp** notes — e.g. `0-9s`, the chorus — possibly with screenshots, or **overall**
     feedback). Adapt automatically: timeline notes → per-segment rows; otherwise → overall section.
  3. Polish the feedback in the designer's professional voice (per the distilled profile): keep it
     specific and actionable for the studio (what's off, the target, the reference), not vague.
  4. **Archive the materials** — the studio's delivered audio file, timestamp screenshots, any
     reference track used to explain the note — with `collect_assets.py` into the delivery folder,
     then generate the Excel there with `build_requirement.py`. Use `<DATA_HOME>/templates/Feedback.xlsx`
     **only if it actually exists**; otherwise the template command must finish first — guide it
     (`make_template.py --source <real brief>` or `--blank`). Never use the script's default
     two-column sheet as a bypass.
     Preserve fonts/format; embed a key screenshot with `--image` and reference the archived paths
     in the notes. Name the folder and document per "Output location & naming", ending in
     `_music_feedback_v<N>`.
  5. Present the delivery (Excel + `ASSETS.md`) — `present_files` in WorkBuddy, full paths in any
     other Agent — and ask if anything needs adjusting.

### 3A — Generate AI-music prompts (per-platform adapters)

Goal: convert a requirement (the Stage-2 Excel, or a direct idea) into **accurate prompts** for a
specific AI music tool, strictly following that tool's **official** prompting documentation, then
tune based on the designer's feedback.

Full procedure: **`references/prompt_generation.md`**. Summary:
1. **Pick the platform.** Ask which AI tool (or read it from the brief). Built-in adapters:
   - `adapters/suno.md` — Suno (v6 family: v6 / v6-wild / v6-mini)
   - `adapters/lyria.md` — Lyria (current: Lyria 3.5, via Gemini app / API / Flow Music)
   - Any other tool → use `adapters/_TEMPLATE.md` to build a new adapter (see below).
2. **Load the adapter** and generate the prompt(s) exactly per its rules and field layout.
3. **Present** the prompt in copy-paste-ready form, with the adapter's tuning tips.
4. **Feedback loop.** When the user reports the result ("bass too weak / not epic enough / structure is messy"),
   diagnose using the adapter's troubleshooting table, revise, and — if the fix is generally useful —
   append it to `<DATA_HOME>/feedback/<platform>.md` so the skill improves over time.

### Adding a new AI music tool (extensibility)
This is a core feature. To support any tool — including future ones:
1. Copy `adapters/_TEMPLATE.md` to `adapters/<toolname>.md`.
2. **Find the official prompting docs.** Try to fetch them from the web first. If you cannot reach
   them, **instruct the user** how to find the official guide (vendor site / in-app help) and ask
   them to paste the content; then write the adapter from that.
3. Fill the adapter: official source URL + version + date checked, prompt anatomy, hard rules,
   field layout, example, troubleshooting. **Base everything on the official docs, never guesswork.**

### Keeping adapters current (official-docs sync)
Every built-in adapter records its **official source, model version, and last-checked date**.

**Check that date at the start of Stage 3A, before generating anything.** AI music platforms do not
just add versions — they *retire* the old ones. On 2026-09-09 Suno shipped v6 and removed v4–v5.5
from the picker the same day, which silently turned a correct adapter into one describing models
that can no longer be selected. A stale adapter here does not degrade gracefully; it produces
prompts for a product that no longer exists.

So:
- **Last-checked date more than ~1 month old, or the user names a version the adapter doesn't
  cover** → re-fetch the official docs before generating, update the adapter, bump the header and
  Changelog. Say so briefly; don't silently generate against stale rules.
- **Prefer a fetchable official spec.** Google publishes one for Lyria, so that adapter is fully
  sourced. Suno does not, so its adapter tags each item **[Official]** vs **[Hands-on]** — keep that
  distinction when editing, and never promote an observation to official wording.
- **Keep the version out of filenames** (`suno.md`, `lyria.md`) — the version belongs in the header,
  so a model bump doesn't require renaming files and fixing references everywhere.
- If you can't reach the docs, say so and guide the user to supply them rather than guessing.

---

## Which channel produces which document

Full details, with the measured evidence behind them: **`references/document_channels.md`**.
Read it before producing anything other than a standard Excel requirement doc.

| Deliverable | WorkBuddy | Any other Agent |
|---|---|---|
| Excel requirement / feedback doc — **the core output** | `scripts/build_requirement.py` filling a template | **the same script**, no host dependency |
| **Any image inside an Excel deliverable** | `build_requirement.py --image` — never an in-cell image | **the same `--image`** |
| Reading existing Word / Excel / PDF | `workbuddy-office-routing` → `workbuddy-docx` / `workbuddy-sheetagent`; PDF → `workbuddy-pdf` | host's readers, else `scripts/read_materials.py` |
| Word / PPT versions (only when asked) | `workbuddy-office-routing` → `workbuddy-docx` / `workbuddy-pptx`; editing an existing file → `workbuddy-local-office-edit` | host's own Office tools; if none, a same-named `.md` beside the Excel |
| Editing a finished deliverable | `workbuddy-office-routing` → `workbuddy-local-office-edit` | re-run `build_requirement.py` |
| Presenting the delivery | `present_files` (Excel + `ASSETS.md`) | list both full paths |

**WorkBuddy's forced routing is expected.** WorkBuddy auto-triggers `workbuddy-sheetagent` /
`workbuddy-office-routing` for requests like "generate / turn into Excel" or "read Word". Do not fight it
and do not disable it: let those channels **read** source material, **inspect** a finished
workbook, do pivot/analysis jobs the user explicitly asks for, and produce the optional Word/PPT
versions. But **never let a generic generator create or re-style the core Excel** — those build a
workbook from scratch, never read `<DATA_HOME>/templates/`, and silently lose the team's house font, row
heights and column widths. The template filler is the only channel for the requirement / feedback
document (apart from the `openpyxl`-unavailable fallback documented above).

**Excel images stay with the script.** An Excel-365 "image in cell" (`xl/richData/`) has a fallback
cell value of `#VALUE!`. These briefs go to an outside studio that may open them in an older Excel,
WPS, or a mail preview, where the concept art would show as an error instead.
`build_requirement.py` writes an ordinary anchored picture that renders everywhere. Word and PPT
have no such issue; images there go through the host channel normally.

Generic routes are fine for a **different** job the user explicitly asks for on a finished file
(e.g. "make a pivot table in this sheet").

### If the designer asks for Word or PPT

Do not refuse — the content pipeline is the same, only the output format differs:

1. Build the content exactly as Stage 2 / 3B would (same brief confirmation, same profile-driven
   polish, same asset archiving into the delivery folder).
2. In WorkBuddy, load `workbuddy-office-routing` first, then produce the file with `workbuddy-docx`
   / `workbuddy-pptx` (or `workbuddy-local-office-edit` when filling an existing template); write it
   into the **same delivery folder** beside the archived assets. In another Agent use its own
   Office tools; if it has none, write a same-named `.md` and say Word/PPT is unavailable here.
3. If the designer has their own Word/PPT house template, open it and fill by **replacing
   placeholders** — that preserves its fonts and layout, same principle as the Excel path.
4. Excel remains the default for anything going to a studio: that is the format they receive today.

---

## Files in this skill

```
ai-music-workflow/
├── SKILL.md                      # this file — fixed commands + workflow gate + routing
├── README.md                     # repository landing page (GitHub), not used at runtime
├── QUICKSTART.md                 # 5-minute onboarding for a designer (not used at runtime)
├── USAGE.md                      # human-facing usage guide (for the designer, not runtime)
├── CHANGELOG.md                  # version history + the rules for bumping a version
├── references/
│   ├── distillation.md           # Stage 1 detailed procedure + version adaptation table
│   ├── requirement_doc.md        # Stage 2 detailed procedure
│   ├── prompt_generation.md      # Stage 3A detailed procedure + adapter rules
│   ├── feedback_doc.md           # Stage 3B — feedback doc for studio-produced music
│   ├── document_channels.md      # WorkBuddy / non-WorkBuddy channel rules + measured evidence
│   └── templates.md              # template conventions (a skill doc, not user data)
├── adapters/
│   ├── _TEMPLATE.md              # blueprint for any new AI music tool
│   ├── suno.md                   # Suno v6 family (official announcement + FAQ based)
│   └── lyria.md                  # Lyria 3.5 (official Gemini API docs based)
├── scripts/
│   ├── ensure_deps.py            # install missing Python deps into THIS interpreter (stdlib only)
│   ├── read_materials.py         # extract text from docx/xlsx/txt/md (no host tools needed)
│   ├── make_template.py          # turn a real doc into a blank template (keeps fonts/format)
│   ├── build_requirement.py      # fill a template (preserves format) + optional --image embed
│   ├── collect_assets.py         # archive the designer's Image/Video/Audio into the delivery folder
│   ├── verify_delivery.py        # QA gate: manifest language / layout / verbatim text / assets
│   ├── profile_store.py          # user data home: init / paths / check / migrate / import / export / stamp
│   ├── workflow.py               # fixed commands: init / status / gate / route (stdlib only)
│   └── package_skill.py          # maintainer tool: version-stamped zip, refuses to ship private data
└── examples/                     # format notes for new users (not used at runtime)
    └── README.md

# NO `data/` folder: the skill directory contains zero personal data. Everything the designer
# owns lives in <DATA_HOME> = ~/Documents/ai-music-workflow (see the workflow gate above), so
# upgrading, reinstalling or deleting the skill folder is always safe.
#
# The GitHub repository carries a `.gitignore` as a development guard, but every distributed
# package EXCLUDES it (`package_skill.py --public`): some Skill hubs reject dotfiles, and it is
# git-only metadata. Package consumers never need it and never have to delete anything by hand.
#
# Deliverables (Excel + archived assets + ASSETS.md) go to a self-contained folder in the USER'S
# WORKSPACE, named <YYYYMMDD>_<PROJECT>_<STUDIO>_<SCENE>_<SUBJECT>_music_order. See
# "Output location & naming" above.
```

## Excel layout guarantees (what the script handles for you)
`build_requirement.py` enforces these, so don't hand-patch the output:
- **Template heights are floors, never overwritten.** A row only grows when its wrapped text needs
  more room, so the designer's house layout (e.g. 60pt field rows) survives.
- **A template is a frame, not a fixed layout.** Excel hard-limits ONE row to 409.5pt, so a long
  requirement body cannot simply be given a taller row. By default the script **inserts rows below
  the oversized cell** and distributes the text across them (numbered sections stay together, text
  is never shortened or dropped), then re-locates the reference picture and re-fits every row.
  The column-A label is then **vertically merged across all of those rows**, so one field label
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

## Delivery quality gate (run before presenting)

```bash
python <skill>/scripts/verify_delivery.py --out-dir <DELIVERY_DIR> --values <values.json>
```
The gate exits 1 on any FAIL. WARN is not fatal, but it MUST be reported to the designer — never
say "everything is ready" while a WARN (typically reference audio still to be copied) is open.

| Check | How it is enforced |
|---|---|
| Manifest language matches the brief language | `collect_assets.py --lang en\|cn\|auto`; the gate compares the manifest language with the sheet name |
| Requirement text preserved verbatim | row splitting grows the layout; the gate compares every field against `values.json` |
| Label cells merged across split rows | `build_requirement.py` merges column A; the gate checks merged ranges |
| Long text readable (alignment, pitch, width) | top-left + indent + 1.7x pitch + reading column baseline 130; the gate checks alignment and width |
| Layout parameters applied to the templates | the baseline (templates + profile) carries them, not a single output file |
| No missing assets, invented deadline or stale placeholders | the gate lists missing relative asset paths, compares values, flags angle-bracket leftovers |

Hard behaviour rules:
- **When a defect is reported, apply the fix and update the baseline** (templates / profile) instead
  of re-proposing it as an option, so the next document cannot regress.
- **Re-open the generated workbook and read it back** before presenting: merged labels, alignment,
  row heights, verbatim body, image anchor, field order, blank `Submit Time`.
- **Excel/WPS locks a workbook it has open.** Generate into a temporary file, then overwrite; if the
  copy is refused, deliver a clearly named new file and tell the designer to reopen rather than save
  the stale window.
- **Never invent a deadline.** `Submit Time` stays blank until the designer gives a date.

## Versioning, packaging / sharing notes

**Version of record:** the `version:` field in this file's frontmatter. `CHANGELOG.md` holds the
history and the rules for when to bump MAJOR / MINOR / PATCH — read it before changing the version.
For this skill "breaking" means the designer must migrate something (their profile, or a delivery
folder layout), not an API change.

**Always package with the script, never by hand:**
```bash
python <skill>/scripts/package_skill.py            # -> dist/ai-music-workflow-<version>.zip
python <skill>/scripts/package_skill.py --check    # audit only, build nothing
```
It reads the version from frontmatter, stamps it into the filename so older releases remain
available to roll back to, and **re-opens the finished zip to verify** nothing private got in —
deleting the package and failing if anything did. Hand-rolled zips have already been observed to
include files that should have been excluded; the script exists so that cannot happen again.

**What never ships** (the skill folder no longer contains any of it; the script still checks as a
safety net):
- `<DATA_HOME>/profile*` — the distilled profile and its backups, learned from real documents; the
  one artefact that cannot be recreated.
- `<DATA_HOME>/inbox/*` — real requirement documents (often an entire project's commissions).
- `<DATA_HOME>/templates/*.xlsx` and `<DATA_HOME>/feedback/*` — private templates and tuning notes.
  They live outside the skill folder, so the packager never even sees them.
- `_user_meta.json` and friends — installer metadata local to one machine; the runtime never reads it.
- `__pycache__/`, `*.pyc`, editor/OS cruft.

`examples/README.md` documents the sample-brief format; real (non-anonymized) briefs never ship.
A user backing up or moving machines uses `profile_store.py export --to <backup.zip>`, which packs
the data home — not the skill folder.

**Other notes:**
- All commands resolve the skill's own folder at runtime — no hardcoded user paths. They need only
  Python 3 and a shell, so the same scripts run inside WorkBuddy, Google Antigravity, Claude Code,
  or any other Skill-capable Agent.
- Python deps are handled **for** the designer — see "Dependencies" above. `openpyxl` (Excel),
  `Pillow` (image embed), `python-docx` (Word distillation) are installed on demand by
  `scripts/ensure_deps.py`; `collect_assets.py`, `profile_store.py`, `workflow.py`, `ensure_deps.py`
  and `package_skill.py` are standard-library only. `verify_delivery.py` re-opens the finished
  workbook with that same `openpyxl` dependency and is pure standard library otherwise.
