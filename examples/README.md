# Examples

Format notes for a new audio designer. Nothing in this folder is used by the skill at runtime.

## sample_briefs/ (optional)

A private build may ship three anonymized sample music requirement documents here (a CG brief, a
Lobby brief, a Story brief), with project / character / studio / composer names redacted to
placeholders (GameX, Character A, `<composer>`, `<reference track>`). **The public release ships
only this format note.**

**A shared package may ship without this folder.** If it is missing, don't treat it as an error —
use your own past requirement documents instead (they produce a far more accurate profile anyway),
or, after init, copy one redacted real brief into `<DATA_HOME>/inbox/`.

When the samples are present, use them in two ways:

1. **As distillation input** — after the init command, hand them over in any form (attachment,
   path or pasted text) and say distill to see how a profile is distilled. Never copy files into
   `inbox/` before init has created the directory.
2. **As a format reference** — open them to see the field layout the templates are based on:
   - CG briefs have a two-part layout: metadata fields + a `Time | Requirements List` timeline block.
   - Lobby / Story / Login briefs are a single vertical field list.

Never ship real, non-anonymized briefs in a shared package.
