# Examples

Format notes for a new audio designer. Nothing in this folder is read at runtime, and the package
ships no sample documents.

## Brief layouts

- **CG briefs**: metadata fields, then a `Time | Requirements List` block with one row per segment
  (`0-Xs`, `X-Ys`, …) and a `PS:` row.
- **Lobby / Story / Login briefs**: a single vertical list of fields (`Music Type`, `Duration`,
  `Order of Music`, `Requirement`, `Reference Picture`, `Format`, `Sample Names`,
  `Reference Music`, `Submit Time`).
- **Feedback documents**: project / type / version fields, an overall impression, then an optional
  `Time | Feedback` block.

Column A holds the labels and column B the values. Labels become the JSON keys when a template is
filled.

## Getting started without documents

Distill from your own past briefs; they give a far more accurate profile than any sample. With no
documents at all, describe how you write briefs and the workflow writes a baseline profile marked as
such. A blank template can be generated and replaced later with one built from a real brief.

If you publish your own examples, write them from scratch. Do not adapt real briefs: renaming the
project and characters is not enough when the musical direction itself is recognisable.
