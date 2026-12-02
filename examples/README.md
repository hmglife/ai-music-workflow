# Examples

Format notes for a new audio designer. Nothing in this folder is used by the skill at runtime.

## sample_briefs/ (optional)

Some releases ship three anonymized sample music requirement documents here (a CG brief, a Lobby
brief, a Story brief), with project / character / studio / composer names redacted to placeholders
(GameX, Character A, `<composer>`, `<reference track>`).

**A shared package may ship without this folder.** If it is missing, don't treat it as an error —
use your own past requirement documents instead (they produce a far more accurate profile anyway),
or copy one real brief into `~/Documents/ai-music-workflow/inbox/` after redacting names.

When the samples are present, use them in two ways:

1. **As distillation input** — hand them to the skill in any form — attachment, path or pasted text — after the 初始化 command (run `workflow.py init`
   first if the data home is missing) and run Stage 1 to see how a profile is distilled.
2. **As a format reference** — open them to see the field layout the templates are based on:
   - CG briefs have a two-part layout: metadata fields + a `Time | Requirements List` timeline block.
   - Lobby / Story / Login briefs are a single vertical field list.

Never ship real, non-anonymized briefs in a shared package.
