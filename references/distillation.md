# Stage 1 — Distillation procedure

Goal: learn one audio designer's **working style, aesthetic, and brief-writing habits** from
their own past documents, and persist it so every later stage sounds like them.

All user data lives in ONE folder outside the skill folder — `<DATA_HOME>`, resolved at runtime:

```bash
python <skill>/scripts/workflow.py init                # init: create the data home + config
python <skill>/scripts/workflow.py gate --for distill  # preconditions before distilling
python <skill>/scripts/profile_store.py paths           # every path (never hardcode them)
python <skill>/scripts/profile_store.py check           # schema + legacy + profile version
python <skill>/scripts/profile_store.py status          # human-readable state
```
- `<DATA_HOME>` defaults to `~/Documents/ai-music-workflow/`; `AI_MUSIC_WORKFLOW_HOME` relocates the
  whole folder. It holds `profile.md`, `inbox/`, `templates/`, `feedback/`, `adapters/`,
  `deliveries/`, `data_home.json`, `workflow.json`, `README.md`.
- **The skill folder contains zero personal data.** Pre-2.0.0 locations
  (`~/.workbuddy/ai-music-workflow/`, `<skill>/data/`) are read-only fallbacks / migration sources.

---

## Step 0 — Decide if distillation is needed
- Run `workflow.py gate --for distill` first. If `NEEDS_MIGRATE`, run `migrate` silently (copies
  legacy data, deletes nothing), then re-check.
- If a profile already exists and the user did NOT ask to re-distill → skip; just load it
  (after handling `OUTDATED` per the version adaptation table at the end of this file).
- If re-distilling → run `profile_store.py backup` first, then continue.

### No profile found — ask before distilling
Do **not** assume a missing profile means a new user. They may have upgraded or changed machines,
with the old profile sitting in the replaced folder or a backup. Re-distilling in that case burns
their source material for nothing.

Ask once, plainly:
> "I don't have your profile yet. Have you distilled one before? Give me the path to the old data
> folder (or a backup zip) and I'll import it in one pass — no re-distillation needed."

Then **do the import yourself** — never ask the user to run the command:
```bash
python <skill>/scripts/profile_store.py import --from "<the path they gave>"
```
It accepts a whole data home, an old skill folder, an extracted backup, a bare `profile.md`, or a
`.zip` — and imports the profile plus inbox / templates / feedback as one package. After
importing, show a short summary so the user can confirm it's the right one.
`export --to <backup.zip>` packs the same data home for a machine move.

Only proceed with a fresh distillation once they confirm there's nothing to import.

## Step 1 — Collect source material
Source material may arrive as files in `<DATA_HOME>/inbox/`, as an attachment, a path, or text
pasted straight into the conversation. All of them count; archive what you receive into `inbox/`.
Supported file formats: `.docx`, `.xlsx` / `.xlsm`, `.txt`, `.md`. Old binary `.xls` is **not**
supported — ask for a re-save as `.xlsx`.

1. The init command (`workflow.py init`) must have run already. Resolve `<DATA_HOME>/inbox/`
   with `profile_store.py paths` (never hardcode) and list what is there.
2. If nothing was handed over, ask once:
   > "Send past music briefs, give me a path, or paste a few paragraphs — the more the better."
3. **No historical documents at all is not a dead end.** Ask the designer to describe how they
   write briefs (tone, field habits, delivery conventions) in their own words, then write a
   baseline profile from that, clearly marked as based on spoken input. Say it can be
   refreshed later with re-distil once real documents are available. Never invent preferences.
4. Do NOT proceed to analysis with zero material, and do NOT fabricate a profile from thin air.

## Step 2 — Extract text
**In WorkBuddy**, prefer its built-in readers (`workbuddy-office-routing` → `workbuddy-docx` /
`workbuddy-sheetagent`), then fall back to the script below when the host tools are unavailable.
In any other Agent, use its own readers if it has them, otherwise use this script — it needs no
host capability at all:

```bash
python <skill>/scripts/read_materials.py <DATA_HOME>/inbox --json
```

- It walks the folder, extracts text from every supported file, and prints a JSON array of
  `{file, type, text}` (Excel is flattened sheet-by-sheet, cell by cell).
- If a dependency is missing it prints an auto-install command — run **that** (it installs into the
  same interpreter) and retry. Never hand the designer a `pip` command to run themselves.
- For very large outputs, read file-by-file instead (`read_materials.py <one-file>`).

## Step 3 — Analyze
Read all extracted text and infer, with evidence, the designer's patterns. Look for:

- **Document structure & fields** — which fields they always fill (project, scene / usage, duration,
  structure, loop style, reference tracks, mood, instruments, delivery format, deadline …), in what
  order, and with what column layout.
- **Writing voice** — terse vs. descriptive; Chinese/English mix; how they phrase moods and
  references; whether they cite reference tracks or describe vibes.
- **Aesthetic tendencies** — recurring genres, instrumentation, tempo ranges, emotional palette,
  production preferences, things they consistently avoid.
- **Music-type conventions** — e.g. CG vs Lobby vs Battle: structure (intro+loop+end?), typical
  length, looping requirements, dynamics.
- **Workflow habits** — naming conventions, versioning, how deliverables are specified, any
  recurring instructions to the composer/AI.

Prefer concrete, quoted evidence over guesses. If the inbox is thin, say so and mark low-confidence
items.

## Step 4 — Write the profile
Write it to `<DATA_HOME>/profile.md` (resolve with `profile_store.py paths`; `init` creates the
folder). **Never write user data into the skill folder.** Then run `profile_store.py stamp` once
so the new profile carries the current `_Skill version: X.Y.Z_` marker.

Use this structure (fill from evidence; omit a section if no evidence):

```markdown
# Audio Designer Profile
_Distilled on <YYYY-MM-DD> from N documents in the inbox/_

## 1. Identity & scope
- Role / domain (e.g. game audio designer), typical music types handled.

## 2. Brief-writing voice
- Tone, language mix, level of detail, signature phrasings (with 1-2 short quoted examples).

## 3. Standard requirement fields (and order)
- The fields they consistently include, the order, and any house formatting.

## 4. Aesthetic profile
- Preferred genres / instruments / tempo ranges / mood palette / production traits.
- Things they avoid.

## 5. Music-type conventions
- Per type (CG / Lobby / Battle / …): structure, length, loop behavior, dynamics.

## 6. Workflow & deliverable habits
- Naming, versioning, formats, recurring instructions.

## 7. Open questions / low-confidence items
- Anything the agent inferred weakly and should confirm with the user.
```

## Step 5 — Confirm with the user
Show a concise summary (not the whole file) of what was learned and explicitly surface the
"open questions" so the user can correct them. Apply corrections to the profile.

Tell the user distillation is complete and that future requests will follow this profile, and that
they can re-run anytime with "re-distil".

---

## Profile version adaptation (when the Skill is upgraded)

The profile outlives the Skill: it lives outside the skill folder and is **not** replaced on
upgrade. Most of it (voice, aesthetics, field sets, confirmed decisions) is version-independent
and must never be rewritten. A few entries describe the Skill's *delivery contract* and can go
stale when that contract changes — e.g. the feedback-document naming rule.

`profile_store.py check` compares the Skill's `version:` with the profile's
`_Skill version: X.Y.Z_` marker (older profiles have no marker). When it reports `OUTDATED`,
adapt **incrementally**:

1. `profile_store.py backup` (also done automatically by `stamp`).
2. Apply **every table row newer than the profile's marker**, in ascending order — an unmarked
   legacy profile starts at the first row. A later "no content change" row does NOT cancel an
   earlier row's edit (a 1.0.0 profile upgrading straight to 2.0.0 still needs the 1.1.0 §6
   naming fix). Revise only the sections each row lists, in the designer's own voice. Keep
   quoted evidence and the distillation note. Do not re-distil, do not add preferences, do not
   touch §2 / §3 / §4 / §5 / §7.
3. `profile_store.py stamp` — writes the new marker and backs up the previous copy.
4. Show the designer a 2–3 line summary of what changed and let them correct it.
5. A brand-new profile written from Step 4 gets the marker immediately (run `stamp` once).

### Version adaptation table

| Skill version | Profile sections affected | What to change |
|---|---|---|
| **2.2.0** | §6 Workflow & deliverable habits, only if it names an archive folder | Deliveries now go to `<DATA_HOME>/deliveries/<PROJECT>/` (configurable). If §6 names an older archive folder such as `音乐设计/`, replace that folder with the new location; keep the naming formula and everything else as is. Otherwise run `backup` + `stamp` only. |
| **2.1.1** | **none** — instruction-language unification only | English instruction files change what the agent reads, not what the designer sees: voice, aesthetics, field sets, folder structure and the profile itself are untouched, and user-facing lines stay in their language. Run `backup` + `stamp` only, **no content revision**. |
| **2.1.0** | **none** — no delivery-contract change | Adds the three fixed commands / workflow gate and a mandatory pre-delivery QA gate, delivery-language `ASSETS.md`, and automatic long-body layout (split rows / merged labels / top-left alignment). Naming, field set, folder structure and the profile itself are unchanged: run `backup` + `stamp` only, **no content revision**. `check` reporting `OUTDATED` after upgrading is expected. |
| **2.0.0** | **none** — location-only release | All user data moved into one `<DATA_HOME>` (`~/Documents/ai-music-workflow/`); the skill folder is now empty of personal data. **This row changes no profile content**: run `init` + `migrate`, then `stamp` — but only after applying any older rows the profile has not reached yet (e.g. 1.1.0's §6 fix). |
| **1.1.0** | §6 Workflow & deliverable habits | Feedback documents are named `..._music_feedback_v<N>` (not "original brief name + (feedback)"); the delivery folder and its main `.xlsx` share one name; deliveries go into the `音乐设计/` archive root with `Image/` `Video/` `Audio/` + `ASSETS.md` (superseded in 2.2.0 by `<DATA_HOME>/deliveries/`). Requirement-document naming itself is unchanged — the 1.1.0 formula was derived from this profile's own habit. |
| **1.0.0** | baseline | none |

> Add a row here whenever a future release changes the delivery contract. If a release changes
> nothing about how the designer names or delivers work, no row is needed — after `stamp`,
> `check` simply reports `CURRENT`.