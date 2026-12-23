---
name: final-review
description: Run an independent check of the prepared return data before the user submits. Use when the user says "check everything" or "ready to submit".
---
1. Make sure the Lohnsteuerbescheinigung values are in `private/documents.md` (template `templates/documents.template.md`); if not, collect them first.
2. Run `python -m taxhelper summary --year YEAR` so `private/YEAR-summary.md` is current.
3. Delegate to the `return-reviewer` subagent. It runs `intake-check`, `crosscheck`, `deadline` and the refund estimate itself; do not run them again.
4. Present its issues ranked by risk. Do not fix anything without the user's confirmation.
5. Finish with: "Verify against ELSTER's own plausibility checks (Prüfen) before sending."
