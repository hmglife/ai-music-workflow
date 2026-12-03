# Changelog

All notable changes to **ai-music-workflow** are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/); versioning follows the rules below.

The version of record lives in one place only: the `version:` field in `SKILL.md`'s frontmatter.
The packaging script reads it from there, so there is nothing to keep in sync by hand.

---

## Versioning rules (read before bumping)

This is a workflow skill, not a library. "Breaking" therefore does **not** mean an API change — it
means **the designer has to do something, or work they already produced stops behaving the same.**
Two things carry that risk: their **distilled profile** and their **delivery folders**.

| Bump | When | Examples from this project's own history |
|---|---|---|
| **MAJOR** `x.0.0` | The user must migrate something, or existing artefacts no longer match | **2.0.0: all user data moved into one `~/Documents/ai-music-workflow/` home** (profile / inbox / templates / feedback); earlier: profile moved out of the skill folder, delivery layout changed; a template's field set changes so old briefs no longer regenerate identically |
| **MINOR** `1.x.0` | New capability, nothing existing breaks | asset archiving; Word/PPT output; a new platform adapter; profile import tooling |
| **PATCH** `1.0.x` | Fixes and corrections only | layout/formatting bugs; wrong or outdated wording in docs; refreshing an adapter's details within the same platform |

Two judgement calls worth stating, because they are not obvious:

- **An adapter rewrite for a retired model is MINOR, not PATCH.** When a platform retires the model
  an adapter targeted (Suno did exactly this), the old adapter does not degrade — it produces
  prompts for something that no longer exists. That is a capability change, not a typo fix.
- **A change to what lands in the delivery folder is MAJOR**, even if the code change is small.
  The folder is handed to an outside studio; a designer who has already sent v1 folders should not
  silently get a differently-shaped v2.

### Release checklist
1. Run the official validator, and run a real end-to-end generation **with one of your own
   templates** (the public package ships none).
2. Update this file: move work out of *Unreleased* into a dated version heading.
3. Bump `version:` in `SKILL.md`.
4. `python scripts/package_skill.py --public` — reads the version, **excludes every personal Excel
   template, the local SkillHub icon and installer metadata**, refuses to package private data or
   local absolute paths, and writes `dist/ai-music-workflow-<version>.zip`.
5. Refresh the **git repo folder from that zip** — never turn the live skill folder into a repo.
   GitHub's web drag-and-drop ignores dotfiles, so the only reliable protection is a repo
   folder that physically contains no private data. **Delete stale template `.xlsx` files left over
   from older releases.** Then publish a Release with the zip attached (the audience are audio
   designers, not developers — they download a file, they don't clone). Keep the tag `vX.Y.Z` and
   asset name `ai-music-workflow-X.Y.Z.zip` consistent with the previous release, so whatever the
   SkillHub sync follows stays compatible.

---

## [Unreleased]

_Nothing yet._

---

## [2.1.1] — 2026-12-03

PATCH: instruction-language unification. No behaviour, data or delivery-contract change.

### Changed
- **The Skill's own instruction files are now entirely in English**: `SKILL.md`, `references/`,
  `adapters/`, `examples/README.md` and `CHANGELOG.md`. The Chinese quick-rules card and all
  Chinese narration / prompt examples were translated; the fixed commands are `init`, `distill`
  and `template`.
- **Added a hard rule**: every line addressed to the designer must be in the designer's own
  language (Chinese for the shipped profile). English quotes in the instruction files are
  templates, not literal output. Chinese trigger keywords in the frontmatter `description` and
  the literal `音乐设计/` delivery folder name stay as functional data.
- Human-facing description documents (`README.md`, `QUICKSTART.md`, `USAGE.md`), the publish
  release notes and runtime Chinese artefacts (user-facing CLI guidance, the Chinese `ASSETS.md`
  template) remain in Chinese.
- `[Official]` / `[Hands-on]` replace the Chinese evidence tags in the platform adapters.

### Audit follow-up
A cold-start re-audit (no prior conclusions) additionally fixed a stale
"no profile yet, results are generic" allowance in `references/prompt_generation.md`
and made explicit fixed commands outrank material inference in `workflow.py route`, so
a command said together with an attachment is no longer mis-routed. No behaviour change
to the gate itself.

A three-pass independent audit (static content matrix, release-artifact / git blob
verification, runtime end-to-end) found and fixed residual translation artefacts in the
adapter template and script docstrings, plus clarified the CLI-name vs Chinese-utterance
mapping. No behaviour change.

A fourth full audit (fact rediscovery, sentence-level review, runtime replay) fixed two
Chinese-labelled output-presentation headings left in the English Suno / Lyria adapters,
clarified that `build_requirement.py`'s no-template mode is diagnostic only (the workflow
gate blocks it as a delivery route), and corrected two historical v2.0.0 release-note lines
that described data-home creation as automatic. No behaviour change.

### Upgrade
No migration. Profile format, data home and delivery layout are unchanged. `check` may report
`OUTDATED` after the version bump; apply `backup` + `stamp` only, with no content revision.

---

## [2.1.0] — 2026-12-01

MINOR: fixed setup commands with a workflow gate, a delivery quality gate, readable long briefs,
and asset manifests that follow the delivery language. Repacked and re-published under the same
version on 2026-12-02. No migration required — profile format and delivery-folder layout unchanged.
The wider private-template column is a local setting; templates are not part of the distributed
package.

### Fixed
- `collect_assets.py` wrote `ASSETS.md` in hard-coded Chinese even when the delivered Excel brief
  was in English (StudioX). The manifest is part of what the studio reads, not an internal note.
  `--lang en|cn|auto` now localises the whole file; `auto` reads the delivered workbook's sheet
  name, then the note language, and persists the choice in `.assets_meta.json` so a later refresh
  keeps it. Notes should be written in the delivery language too.
- `build_requirement.py` clamped any requirement body taller than Excel's 409.5pt single-row
  limit and only printed `[warn]`, silently hiding the lower half of a long brief. It now grows the
  LAYOUT: oversized value cells are split across inserted rows at numbered-section boundaries,
  the text is preserved verbatim, the reference picture and every following field are re-located,
  and all row heights are re-fitted. Fonts, borders, column widths and field order are untouched.
- After splitting a long body, `build_requirement.py` left column A un-merged (a stack of empty,
  grid-lined label cells) and inherited the templates' centred alignment for long text, making the
  delivered sheet hard to read. Label cells are now vertically merged across every
  split block; long / multi-line values in column B are top-left aligned with a one-step indent;
  line pitch is 1.7x plus 12pt cell padding, and the block splitter uses those same constants so
  no produced block can exceed one Excel row.

### Added
- `build_requirement.py`: `--no-expand-long-cells` restores the old clamp-and-warn behaviour;
  `--col-width-b <n>` overrides column B's width when a wider reading column is wanted;
  `--no-merge-labels` disables vertical label merging.
- `collect_assets.py`: `--lang en|cn|auto` (default `auto`, backwards-compatible).
- **`scripts/verify_delivery.py` — the delivery quality gate.** Re-opens the finished workbook and
  checks manifest language vs sheet name, row heights, merged label ranges, long-text alignment,
  reading-column width, verbatim field text against `values.json`, embedded image, leftover
  placeholders, an invented `Submit Time`, and whether every relative path in `ASSETS.md` exists.
  Exit 1 on any FAIL; WARNs (typically reference audio still to be copied) must be reported to the
  designer. Verified against a real delivery (11 PASS / 1 WARN / 0 FAIL) and a deliberately broken
  fixture (6 FAILs).

### Added — 2026-12-02 refresh (same version, no bump)

This is a behaviour and documentation refresh of 2.1.0, not a new version: the distributed zip was
rebuilt and re-published under `v2.1.0`. No profile or delivery migration is required.

- **`scripts/workflow.py` — three fixed commands and a hard prerequisite gate.** init creates the
  data home plus `workflow.json`; distill produces `profile.md`; template produces at least one
  Excel template. `gate --for work` blocks every producing task (exit 1) until config, profile and
  template all exist, and returns the exact guidance to relay to the designer. `status` derives
  readiness from real files, never from a "done" flag, so a broken config or a missing template
  re-opens that command.
- `route --text/--attachment/--paths` classifies any form of material handover (attachment, path,
  pasted text, @-reference, old data home, backup zip) against the current state and names the
  command the designer is actually doing; semantic judgement stays with the agent.
- `make_template.py --blank` builds a neutral two-column skeleton so template can complete even
  with no historical brief; `--source <real doc>` remains the preferred path.
- All user-facing docs now describe the setup chain instead of "three independent stages", remove
  the "first use auto-inits the data home" contradiction, and stop offering the default two-column
  sheet as a way to skip template. Existing users see one idempotent init prompt on upgrade.
- **Baseline profile path**: distill no longer dead-ends when the designer has no historical
  documents — spoken brief-writing habits produce a clearly marked baseline profile,
  refreshable later with re-distil. Materials supplied live in the conversation count.
- **Sentence-level fact check**: README / QUICKSTART / USAGE / SKILL.md / release notes now
  state that Python 3 is required while only Python *packages* are auto-installed; removed
  contradictory "three stages" / "only Excel templates" / absolute "no host tools" claims,
  fixed stage numbering, the missing `workflow.json` in the data tree, and the sample-brief
  wording. Historical release notes were updated with the same correction.

### Changed
- `SKILL.md` now has a fourth do-not-break rule (run the gate before presenting) and a
  "Delivery quality gate" section listing the checks and the layout baseline. `references/requirement_doc.md`
  gained a mandatory Step 4b.
- `SKILL.md` ("Excel layout guarantees", "Archiving the designer's materials") and
  `references/requirement_doc.md` Step 4 state that a template is a frame, that long briefs must
  never be shortened to make the layout fit, that labels are merged and long text is top-left
  aligned, and that `ASSETS.md` follows the delivery language.
- **Default reading column widened: all six private templates now use B = 130 (was 100.6).**
  A 4,000-character body now wraps into fewer lines (max row 358.8pt -> 256.8pt, 14 rows -> 13).
  `--col-width-b` remains available for a one-off override; the distilled profile records the new
  baseline.
- **Docs synced to the shipped version.** Version banners (`README.md`, `USAGE.md`), layout
  descriptions (`references/templates.md`, `references/feedback_doc.md`), the version adaptation
  table, `QUICKSTART.md` and the `scripts/` file-tree notes all describe 2.1.0.
- `README.md`'s install link is now an absolute Releases URL. The old relative `../../releases`
  worked on GitHub but resolved to the wrong address when a skill marketplace rendered the same
  README; the shipped package now carries a link that works in both places.

---

## [2.0.0] — 2026-12-01

MAJOR: **one user data home, zero personal data in the skill folder.** A one-time migration is
needed; the script performs it. 1.1.0 was never published and remains in the history as a milestone.

### Added
- **One folder for everything the designer owns**: `~/Documents/ai-music-workflow/` with
  `profile.md` (+ automatic backups), `inbox/`, `templates/`, `feedback/`, `data_home.json` and
  `README.md`. `AI_MUSIC_WORKFLOW_HOME` relocates the whole root. The skill folder can now be
  deleted, replaced or clean-installed with no risk to the designer's configuration.
- `profile_store.py` is now the data-home manager: `init` (idempotent structure + README),
  `paths`, `status`, `check`, `migrate`, `import`, `export`, plus `backup` / `stamp` / `path` /
  `version`. `migrate` and `import` **copy, never delete**; pre-2.0.0 locations stay readable.
- **Whole-home import / export**: one folder or zip moves profile, source documents, private
  templates and tuning notes together. No re-distilling on a new machine.
- **Version check covers the data home too**: `check` verifies `schema_version`, legacy residue and
  the profile's `_Skill version:` marker, reporting `NEEDS_MIGRATE` / `OUTDATED` / `CURRENT` with
  an explicit action for each.

### Changed
- Every path in SKILL.md / references / user docs resolves through `profile_store.py paths` instead
  of being hard-coded. The skill's `data/` folder is **gone**; template conventions moved to
  `references/templates.md`. `package_skill.py`'s exclusions are now defence in depth rather
  than the primary privacy guard. `.gitignore` is deliberately NOT distributed — some Skill
  hubs reject dotfiles, and the data home already keeps all personal data out of the skill folder.
- `package_skill.py --public` still refuses to ship private files or local absolute paths.

### Migration (run by the assistant, never by the designer)
1. `init` → create the new data home.
2. `migrate` → copy profile + backups + inbox + templates + feedback from
   `~/.workbuddy/ai-music-workflow/` and `<skill>/data/` (originals untouched).
3. `check` → `OUTDATED`; **2.0.0 changes no profile content** (location-only release), so just
   `stamp`. See the version adaptation table in `references/distillation.md`.
4. Clean-update the skill folder directly from the release zip — nothing private to preserve.

### Fixed
- **Cross-version adaptation gap.** A profile jumping from 1.0.0 straight to 2.0.0 could skip
  the 1.1.0 §6 feedback-naming fix, because the 2.0.0 row says "no content change" — and
  `stamp` would then make the omission undetectable. SKILL.md, `references/distillation.md`
  and `check`'s output now require applying **every** intermediate row in ascending order
  before stamping.
- **`.gitignore` excluded from distributed packages, retained in the GitHub repo.** Some Skill
  hubs reject dotfiles, so `package_skill.py --public` now excludes it explicitly as a guard;
  the repository still keeps its own copy as a development guard against accidental commits.
  It is git-only metadata, and 2.0.0's data home already guarantees the skill folder holds no
  personal data — so SkillHub uploaders need to delete nothing.

---

## [1.1.0] — 2026-12-01

MINOR: new capability + correctness fixes. No existing profile or already-sent delivery folder
needs migrating — the naming rule applies to **new** deliveries only.

### Added
- **Cross-environment document channels.** SKILL.md now detects whether it runs in WorkBuddy or in
  another Skill-capable Agent (Google Antigravity, Claude Code, …) and dispatches reading,
  Word/PPT generation, editing and presentation accordingly. The core Excel pipeline stays with
  `build_requirement.py` in **every** environment, so a non-WorkBuddy host still produces the same
  formatted document. Full dispatch table + measured evidence in `references/document_channels.md`.
- **Chinese "read this first" rule card** at the top of SKILL.md (environment check, channel
  dispatch, three hard rules, naming formula, template check), written for weaker models that must
  not have to infer rules from prose scattered across references.
- **Delivery naming matching the designer's real archive**:
  `<YYYYMMDD>_<PROJECT>_<STUDIO>_<SCENE>_<SUBJECT>_music_order`; folder and `.xlsx` share the
  name; feedback ends `_music_feedback_v<N>`; deliveries go into the existing `音乐设计/` root
  instead of an extra `output/` layer; asset-name guidance added.
- **Degraded path when `openpyxl` cannot be installed**: host spreadsheet tool → Markdown, always
  with archived assets and `ASSETS.md`, always stated plainly (never a silent style downgrade).
- **Public-release hygiene.** `package_skill.py --public` excludes every personal Excel template,
  the local SkillHub icon and installer metadata, and refuses to build when a local absolute path
  leaks into a text file. Documentation examples were redacted to generic placeholders (`GameX` /
  `StudioX` / `Hero`) — the 1.1.0 draft had used real project / studio / character names as naming
  examples. The published package ships `data/templates/` **empty** and guides a new user to
  distil a profile and bootstrap their own template from a real document.
- **Profile version adaptation.** `profile_store.py check` compares the Skill version with the
  profile's `_Skill version: X.Y.Z_` marker; `stamp` records an adaptation with an automatic
  backup. The profile gate now handles an outdated profile by revising only the delivery-contract
  entries listed in `references/distillation.md` — never re-distilling or rewriting the designer's
  voice / aesthetics / field sets / confirmed decisions.

### Fixed
- **Obsolete WorkBuddy tool names.** Replaced `tencent-docs-sheet-generation`,
  `tencent-docs-routing`, `tencent-local-office-edit`, `sheet_insert_image`, `sheet_get_cell_data`
  with the current `workbuddy-office-routing` / `workbuddy-sheetagent` / `workbuddy-docx` /
  `workbuddy-pptx` / `workbuddy-local-office-edit` / `workbuddy-pdf` / `present_files`.
- **Conflict with WorkBuddy's forced routing.** The skill no longer says "never route to a
  spreadsheet subagent" — the host triggers those skills automatically. It now states the division
  of labour: host channels read / inspect / produce Word-PPT, the script alone writes the core Excel.
- **Phantom template names.** `CG.xlsx` and `Feedback.xlsx` were documented as shipped but are not
  in the package. Every entry point now lists `data/templates/` at runtime and bootstraps a missing
  template (`make_template.py`, or the default two-column sheet with consent) instead of failing.
- **Phantom directories.** Docs no longer assume `data/inbox/`, `data/feedback/` or
  `examples/sample_briefs/` exist; a real `.gitignore` now ships to back up the privacy promise.
- **`.xls`** was advertised as readable although openpyxl cannot open it; it now produces an
  explicit re-save-as-`.xlsx` hint instead of a confusing error.
- **`package_skill.py`** used the install folder name (`ai-music-workflow__skillhub`) for the zip
  and its top-level folder; it now reads the `name:` field from SKILL.md frontmatter.
- **`profile_store.py`** accepts `AI_MUSIC_WORKFLOW_HOME` so a non-WorkBuddy host can relocate the
  profile. The default path is unchanged, so existing profiles stay where they are.
- **`package_skill.py` crashed after a successful build** when the zip and the workspace were on
  different Windows drives (`os.path.relpath` raises `ValueError` for C: vs E:). The cosmetic path
  print is now guarded, so a good build reports success normally.
- Installer metadata `_meta.json` (owner id / publish timestamp) is now excluded from shared
  packages; a real `.gitignore` backs up the privacy promise.
- `description` no longer pins "Lyria 3" (the adapter targets Lyria 3.5); Chinese trigger phrases
  added for intent matching.

---

## [1.0.0] — 2026-09-11

First release intended for sharing with other audio designers. Everything below was validated by
real end-to-end runs, not just review.

### Added
- **Stage 1 — profile distillation.** Reads a designer's own past requirement documents
  (`.docx` / `.xlsx` / `.txt` / `.md`) and distils a reusable profile: writing voice, aesthetic
  defaults, per-music-type conventions, delivery habits.
- **Stage 2 — requirement documents.** Turns a spoken idea into a template-conformant Excel brief.
  The generator fills an existing template rather than building a workbook, so the team's house
  font and layout are inherited exactly.
- **Stage 3A — AI-music prompts** via pluggable per-platform adapters, each recording its official
  source, model version and last-checked date. Ships with Suno and Lyria adapters plus a template
  for adding any new tool.
- **Stage 3B — feedback documents** for music produced by an external studio, in both
  per-timestamp and overall-impression modes.
- **Self-contained delivery folders.** Every reference the designer provides (image / video /
  audio / other) is copied beside the document and listed in a generated `ASSETS.md`, so the studio
  receives one package instead of a document referring to files it never got.
- **Upgrade-safe profile storage.** The distilled profile lives outside the skill folder, with
  `profile_store.py` to locate, back up, migrate and import it — including importing from an older
  skill folder, a bare `profile.md`, or a zipped backup.
- **Word / PPT / other formats** on request, produced through the host's local Office channel,
  including filling a designer's own Word/PPT template.
- **`QUICKSTART.md`** — a 5-minute onboarding path for a designer who has never used this before:
  what to install, how to distil a profile, how to build a template from their own real document,
  and the exact phrases that trigger each stage.
- **Docs for three audiences**: `README.md` (repository landing page), `QUICKSTART.md` (5-minute
  path for a designer), `USAGE.md` (full guide), plus `references/` for the assistant itself.
- **Versioning, changelog and a packaging script** with a built-in privacy guard (this release).
- **Zero-setup dependencies.** The designer never installs anything: `scripts/ensure_deps.py`
  installs what a job needs into the *same* interpreter that runs the scripts, and the assistant is
  instructed to do this silently and retry. A raw `pip install` hint was the wrong instruction
  twice over — the designer is not a Python user, and their shell's `pip` may belong to a different
  environment than the one running the scripts, so following it could leave the error in place.
  The script itself is standard-library only, and when installation is genuinely impossible it
  reports what is degraded in plain language instead of handing over a command.

### Fixed
Found by adversarial testing during development; all are user-visible:
- Row heights are now floors that only grow, so the template's designed layout survives; heights are
  clamped to Excel's 409.5pt limit instead of producing a file Excel offers to "repair".
- Line-count estimation uses each cell's real font size and column width, counting CJK as
  double-width.
- Field labels match whitespace-insensitively, so a label wrapped across two lines still fills.
  Unmatched keys now warn instead of vanishing silently.
- Deleting unused placeholder rows no longer leaves row heights behind on the wrong rows.
- **Silent data loss:** real content wrapped in angle brackets — ordinary in Chinese writing — was
  being deleted as if it were an unfilled placeholder. Only never-filled placeholders are removed now.
- Non-string values (lists, booleans, numbers) no longer raise; lists become multi-line text.
- Numbers no longer render as dates: stale date number-formats were cleared from the templates and
  are neutralised on write.
- Missing files and malformed input produce clear errors instead of raw tracebacks.
- **`make_template.py` produced a subtly broken template.** Any label without a built-in
  placeholder had its value blanked, which (a) erased section headers such as the CG timeline's
  `Time | Requirements List`, and (b) left unused rows empty instead of `<placeholder>` — so
  `--clean-placeholders` could no longer detect and remove them. Section headers are now
  preserved, timeline rows are matched by shape, and an unrecognised label gets a generic
  `<label>` hint plus a note listing which labels that applied to. Found while verifying the
  QUICKSTART, whose very first setup step tells a designer to build a template from their own
  document.

### Security / privacy
- The packaging script **refuses to build** if a distilled profile or source documents are present,
  so a fork can never accidentally ship one designer's private material.
- `.gitignore` excludes the same material, so it cannot be committed to a public repository either.
- Manifests record relative paths and original file names only — never absolute paths that would
  expose the designer's machine layout.

### Known limitations
- Excel templates carry one team's house style; other teams should build their own from a real
  document (`make_template.py` keeps fonts and layout).
- A Word/PPT version won't carry that house style unless the designer supplies their own template.
- AI-platform adapters go stale quickly — platforms retire models. Check each adapter's
  last-checked date before a high-stakes batch.
