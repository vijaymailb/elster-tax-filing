---
name: update-figures
description: Update data/key_figures.json and knowledge/key-figures.md for a new tax year using official sources. Use each January or when a figure looks outdated.
---
Follow `UPDATING.md`. Research from official sources first (ELSTER, BMF, gesetze-im-internet.de), then consumer guides to cross-check. Add a new year block; never overwrite old years. Mark each figure `reported` (seen in a source) or `unverified`; use `verified` only for statute or official publication. Run `python -m unittest discover -s tests -t .` afterwards and show the diff to the user for approval.
