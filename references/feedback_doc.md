# Stage 3B — Feedback document (for studio-produced music)

Use this when the music is made by a **professional music studio** (not AI), and the designer has
listened to the studio's delivery and needs to write revision feedback back to the studio.

Goal: turn the designer's listening reactions into a **structured, professional, actionable**
feedback document (Excel) in *their* voice (per the distilled profile) — consistent in look with their
requirement documents.

This is a sibling of 3A (AI prompts). Choose 3B when the producer is a human studio, not an AI tool.

---

## Step 1 — Anchor the feedback to a track
- Identify which delivery this is about. If the Stage-2 requirement Excel exists, reference it
  (project / character / type / the original target) so the feedback reads in context.
- Note the version (e.g. "v1 / first draft / oneshot") — studios iterate, so versioning matters.

## Step 2 — Collect the designer's reactions, and pick the feedback mode
Ask for, or read from the message, the designer's reactions to the track. Then decide the **mode**
automatically from what they give you:

- **Per-timestamp mode** — when the designer gives notes tied to moments ("0-9s too thin", "chorus
  comes in too early", "pull the brass back at 1:12"), and especially for CG music that must hit picture. They may also
  attach screenshots of the moment. → Use a timeline feedback layout (per-segment rows), like
  the CG requirement's `Time | Requirements List` block.
- **Overall mode** — when the feedback is holistic ("too commercial", "not oppressive enough", "mix is muddy"), typical for
  Lobby / Story / Login. → Use an overall feedback section.

If they give both, support both (overall summary + per-timestamp rows). If unsure which, ask one
short question: "Would you like to give notes timestamp by timestamp, or describe your overall impression?"

## Step 3 — Make each note specific and actionable
Vague feedback wastes a studio round-trip. For each point, push toward: **what's off → the target →
a reference if any**. Examples of the shape to aim for (in the designer's voice/language):
- Bad: "sounds off" → Good: "The chorus strings are too full and cover the main motif; I want more air, like the intro's sparse treatment."
- Bad: "rhythm feels wrong" → Good: "The 0:18 transition drags; bring the drums in one bar earlier to match the picture cut."
Keep the designer's habit of also stating **what already works well** (most briefs in `profile.md`
are encouraging + give creative freedom) — lead with a short overall impression, then specifics.

Follow the distilled profile for tone, language (e.g. English to the studio), and terminology.

## Step 4 — Archive the materials, then generate the Excel

First archive everything the designer handed over — the studio's delivered audio file, timestamp
screenshots, any reference track used to explain a note — into the delivery folder:
```bash
python <skill>/scripts/collect_assets.py \
  --out-dir <DELIVERY_DIR> \
  --asset <studio delivery / screenshots / reference tracks> \
  --note "<path>=<what it is / which note it illustrates>" \
  --lang <en|cn>
```
`ASSETS.md` is part of what the studio reads, so `--lang` must follow the brief's language
(`en` for StudioX, `cn` for a domestic team); write the `--note` text in that language too.
`<DELIVERY_DIR>` uses the same naming formula as the requirement delivery, with
`_music_feedback_v<N>` as the suffix — e.g.
`<DELIVERY_ROOT>/GameX/20260908_GameX_StudioX_login_hero_music_feedback_v1/`. Get the folder with
`workflow.py delivery-dir --name <DELIVERY_NAME> --create`; folder and `.xlsx` share the same name.

Archiving the **studio's delivered track** matters most here: the feedback only makes sense next to
the version it critiques, and v2 review needs v1 on hand.

**List `<DATA_HOME>/templates/` first.** If `Feedback.xlsx` actually exists, use it (same house style/fonts
as the requirement templates) and inspect its layout:
```bash
python <skill>/scripts/build_requirement.py --inspect <DATA_HOME>/templates/Feedback.xlsx
```
If it does not exist, build it once from a requirement template with `make_template.py`
(it keeps fonts/format), or guide the template command (a real past brief, or `--blank` after confirming).
Never omit `--template` to skip that command: the workflow gate blocks delivery
until at least one template exists.

Fill it and write into the **same delivery folder** (NOT the skill folder):
```bash
python <skill>/scripts/build_requirement.py \
  --template <DATA_HOME>/templates/<feedback-template>.xlsx \
  --data <values.json> \
  --out <DELIVERY_DIR>/<DELIVERY_NAME>.xlsx \
  [--image <archived screenshot>]
```
- Meta fields (project / type / version / overall impression) fill by label. Labels match
  whitespace-insensitively; `--inspect` prints the exact keys to use.
- **Per-timestamp rows**: the template has a `Time | Feedback` block; fill segment rows by using the
  segment label (e.g. `"0-9s"`) as a JSON key, like the CG requirement timeline. You can also rename
  the placeholder segment labels (`0-Xs`…) to the real timestamps.
- **Overall mode**: don't fill the timeline rows; add `--clean-placeholders` to drop the unused
  `<...>` rows so the doc stays clean (just meta + overall impression + notes). The script also
  removes the now-orphaned `Time | Feedback` header automatically and keeps every remaining row's
  height correctly aligned, so no manual cleanup is needed.
- `--image` embeds a referenced screenshot into the Reference/Picture row — pass the **archived**
  copy so the doc and its asset stay together.
- Reference the archived paths inside the notes (e.g. "compare with 0:18 in `Audio/v1_delivery.wav`").
  Assets live in `Image/` `Video/` `Audio/` `Other/` directly inside the delivery folder.
- Heed any `[warn]` about unmatched keys (a typo — the value gets appended at the end). Since
  2.1.0 an over-long body is split into extra rows automatically (labels merged, text top-left
  aligned), so a clamped-row warning only appears with `--no-expand-long-cells`.

If template was completed with `--blank`, say clearly that its neutral skeleton does not inherit
the house style (fonts / row heights) — a real template is preferred for consistency. The
workflow gate never allows the default two-column sheet as a bypass.

## Step 4b — Run the delivery quality gate (mandatory)

```bash
python <skill>/scripts/verify_delivery.py --out-dir <DELIVERY_DIR> --values <values.json>
```
Never present a delivery with a FAIL; report every WARN honestly (e.g. a missing asset or a
leftover placeholder). The gate also checks that `ASSETS.md` speaks the delivery language.

## Step 5 — Present & confirm
Present the delivery (feedback Excel + `ASSETS.md`): `present_files` in WorkBuddy, full paths in
any other Agent. Note the version and mode used. Ask whether anything needs adjusting before it
goes to the studio.

## Notes
- This branch does **not** use the AI adapters or `<DATA_HOME>/feedback/` (that folder is for tuning AI
  prompt rules, a different thing). Studio feedback documents are deliveries and go to the delivery root.
- Across revision rounds, bump the version (v1 → v2) and, if helpful, keep prior feedback context so
  the studio can see what changed.