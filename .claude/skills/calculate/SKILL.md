---
name: calculate
description: Compute commute allowance, home office flat rate, Werbungskosten vs Pauschbetrag, household-services tax reduction, maintenance for relatives, income tax and joint-vs-separate assessment with the deterministic calculators. Use whenever a deduction amount or tax comparison is needed instead of doing the arithmetic yourself.
---
Run `python -m taxhelper calc <commute|homeoffice|compare|household|unterhalt|tax|splitting|refund|zve|commute-days|vorsorge|kap|estimate> --year YEAR ...` (see `python -m taxhelper calc -h`). Years 2023 to 2026 are supported.
- `unterhalt`: once per supported person; needs `--country` (or `--group 1-4`) and `--paid` (EUR by bank transfer to their own account); optional `--own-income`, `--kv-pv`, `--other-supporters`.
- `splitting`: needs `--zve-joint` (taxable income, not gross salary); optional `--zve-spouse` and `--zve-self`. It is an approximation of tariff income tax only.
- `zve`: rough taxable income from `--gross` (all earners), `--earners`, `--joint`, `--werbungskosten`, `--sonderausgaben`, `--vorsorge` (deductible Vorsorge the user computed in ELSTER; compute it with `vorsorge`), `--other-deductions`, `--children`, `--kindergeld-months`. It does the Kindergeld vs Kinderfreibetrag check; if the Kinderfreibetrag wins, pass its `zve` and `kindergeld_addback` to `refund --kindergeld-addback`.
- `commute-days`: `--state` (Bundesland), `--vacation`, `--sick`, `--homeoffice`; an estimate of office days, which the user must confirm against their real days.
- `vorsorge`: deductible Vorsorge from the Lohnsteuerbescheinigung lines; use `--docs-file private/documents.md`, `--subsidized-persons`, `--other-persons`. Needs total health and care contributions plus the employer subsidies. Relay its warnings.
- `kap`: capital income taxed by a German bank (`--interest`, `--withheld`, `--allowance-used`); tells whether declaring it in Anlage KAP refunds tax. Foreign banks are out of scope.
- `estimate`: refund range, certain versus borderline deductions (`--certain-werbungskosten`, `--borderline-werbungskosten`, `--vorsorge`, children, withheld amounts, optional `--kap-interest`). Always present it as a range and an estimate.
Other commands: `python -m taxhelper deadline --year Y --mandatory|--voluntary [--adviser]`, `new-year --year Y`, `intake-sync`, `intake-set --match TEXT --value TEXT`.
Report the result and every entry in `warnings` (figures that are not fully verified). Never replace the calculator with your own arithmetic. If it errors with an unknown year or country, tell the user the figures must be added via `update-figures` or the country group looked up in the BMF list.
