---
name: calculate
description: Compute commute allowance, home office flat rate, Werbungskosten vs Pauschbetrag, or household-services tax reduction with the deterministic calculators. Use whenever a deduction amount is needed instead of doing the arithmetic yourself.
---
Run `python -m taxhelper calc <commute|homeoffice|compare|household> --year YEAR ...` (see `python -m taxhelper calc -h`).
Report the result and every entry in `warnings` (figures that are not fully verified). Never replace the calculator with your own arithmetic. If it errors with an unknown year, tell the user the figures must be added via `update-figures`.
