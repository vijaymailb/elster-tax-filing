# Contributing

Thanks for helping. This is a self-help tool for employees in Germany, not tax advice.

## Never include personal data
No Steuer-ID, Steuernummer, IBAN, names, addresses, real amounts or scans in code, issues, screenshots or pull requests. Use fictional data (see `examples/`).

## Figures
- Every figure in `data/key_figures.json` has a tax year, a status (`verified`, `reported`, `unverified`) and a source.
- Use `verified` only when you read the value in the statute text or an official BMF letter. Add the source link to `_sources` and keep `knowledge/key-figures.md` in sync.
- Refresh the figures each January (see `UPDATING.md`): new Grundfreibetrag, tariff coefficients, Soli Freigrenze, BMF Ländergruppen list.

## Code
- Calculations are deterministic and unit-tested. Add a test for every new calculator or figure.
- Run `python -m unittest discover -s tests -t .` before opening a pull request. CI runs the same command plus `python -m taxhelper pii-scan`.
- Add user-visible changes to `CHANGELOG.md` and raise the version in `pyproject.toml` and `taxhelper/__init__.py`.
- Enable the pre-commit hook: `git config core.hooksPath .githooks`.
- Changes to `CLAUDE.md`, `.claude/settings.json` or `.claude/hooks/` are privacy guardrails: explain them in the pull request.

## Scope
Employees (Anlage N), with Werbungskosten, Sonderausgaben, haushaltsnahe Aufwendungen, Kinder and maintenance for relatives. Freelance, rental, foreign income and crypto stay out of scope.
