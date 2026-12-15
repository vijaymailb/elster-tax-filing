---
name: final-review
description: Run an independent check of the prepared return data before the user submits. Use when the user says "check everything" or "ready to submit".
---
Delegate to the `return-reviewer` subagent. Present its issues ranked by risk. Ask the user to run `python -m taxhelper crosscheck` with the `--doc-*` values from the Lohnsteuerbescheinigung first. Also run `python -m taxhelper deadline` for the tax year and `calc estimate` for a refund range. Do not fix anything without the user's confirmation. Finish with: "Verify against ELSTER's own plausibility checks (Prüfen) before sending."
