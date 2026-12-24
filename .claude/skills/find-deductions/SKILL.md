---
name: find-deductions
description: Identify applicable deductions (Werbungskosten incl. commute, home office, equipment and filing costs, Vorsorge, Sonderausgaben, haushaltsnahe Aufwendungen, Kinder, Anlage KAP) with conditions and proof, then the full estimate. Use after documents are checked or when the user asks what they can deduct.
---
1. Delegate to the `deduction-finder` subagent. Present its result grouped by ELSTER Anlage.
2. Ask the user for amounts and facts they have not yet given (office, vacation and sick days, km, work share of each equipment item, filing costs paid in the year, interest, labour costs for household services and craftsmen including the Nebenkostenabrechnung, support for relatives, a spouse's wages). Never guess a work share.
3. Record the stated facts in `private/inputs.md` (template `templates/inputs.template.md`) and run `python -m taxhelper summary --year YEAR`; present `private/YEAR-summary.md` (range, sensitivity, open items) as an estimate.
4. Save a short summary of the deduction discussion to `private/deductions-summary.md`.
