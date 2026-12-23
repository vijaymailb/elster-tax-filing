## What changes

## Checklist
- [ ] No personal data (Steuer-ID, IBAN, names, addresses, real amounts, scans) in any file or screenshot
- [ ] Figures changed? Tax year, status (`verified` / `reported` / `unverified`) and a source link are included, and `data/key_figures.json` matches `knowledge/key-figures.md`
- [ ] `python -m unittest discover -s tests -t .` passes
- [ ] `python -m taxhelper pii-scan` reports nothing (the pre-commit hook in `.githooks/` runs it on staged files)
- [ ] Docs updated: README, `CLAUDE.md`, skills, agents and `knowledge/` match the change
- [ ] Changes to `.claude/settings.json`, `.claude/hooks/` or `CLAUDE.md` are explained below (these are the privacy guardrails)

## Sources / notes
