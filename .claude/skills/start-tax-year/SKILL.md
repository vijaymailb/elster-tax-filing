---
name: start-tax-year
description: Start a German tax return for a given year. Creates private/my-tax-data.md, runs the full intake, screens scope, shows deadline status. Use when the user says "start my tax return", "begin Steuererklärung" or names a tax year.
---
1. Show the disclaimer from CLAUDE.md. Run `python -m taxhelper doctor` and fix every FIX line with the user first.
2. Ask which tax year (if a file for another year exists, run `python -m taxhelper new-year --year Y --carry`, which archives `my-tax-data.md`, `documents.md` and `inputs.md` and copies stable answers marked `(from YEAR, confirm)`; for an old file with new template questions run `intake-sync`) (2023 to 2026 are supported). Check deadline status with `python -m taxhelper deadline --year Y --mandatory|--voluntary [--state XX]` (regular deadline, extended deadline with advisor, voluntary-filing window, weekend and holiday shift; late-filing penalty in `knowledge/key-figures.md`) and tell the user whether the deadline has passed. If `new-year` warns that no figures exist for the year, say so before estimating anything.
3. Delegate to the `tax-intake` subagent, which must ask every question of `templates/my-tax-data.template.md` as described in `knowledge/intake-questions.md`.
4. Run `python -m taxhelper intake-check` (the `tax-intake` subagent does this too). Do not move on while questions are unanswered. Then run `python -m taxhelper crosscheck`; resolve every CONFLICT with the user first. Documents take precedence over typed answers; never infer facts. Tell the user to black out Steuer-ID, IBAN, name and address on any screenshot and to type only the amounts.
5. Summarise: scope result, answers marked `unknown`, deadline status, next step (`check-documents`).

