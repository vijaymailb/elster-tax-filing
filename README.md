# German Tax Helper (elster-tax-filing)

A Claude-powered helper for employees in Germany preparing their income tax return (Einkommensteuererklärung). You file yourself in ELSTER.

Not tax advice. Not a replacement for a Steuerberater or Lohnsteuerhilfeverein.

## Two ways to use it
**1. Chat (no code):** open this folder in Claude Code or Cowork and say "start my tax return for 2025".
**2. Automation (Python):**
Needs Python 3.10+ (calculators alone run on 3.9). On Windows use `python` instead of `python3`.
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export ANTHROPIC_API_KEY=...            # your own key
# If the agent step says the Claude Code CLI is missing: npm install -g @anthropic-ai/claude-code

mkdir -p private/inbox                  # drop PDFs/photos of payslip, invoices, receipts here
cp templates/my-tax-data.template.md private/my-tax-data.md   # fill in
python -m taxhelper run --year 2025     # extract -> aggregate -> agent review -> private/report.md
```
Individual steps:
```bash
python -m taxhelper extract                          # documents -> private/extracted/*.json (asks before upload;
                                                     # already-processed files are skipped, --force to redo)
python -m taxhelper aggregate --year 2025            # totals -> private/summary.json
python -m taxhelper calc commute --year 2026 --km 18 --days 190
python -m taxhelper calc homeoffice --year 2025 --days 60
python -m taxhelper calc compare --year 2025 --commute 1300 --homeoffice 360 --other 240
python -m taxhelper calc household --year 2025 --handwerker 420
```
Tests: `python -m unittest discover -s tests -t .`

Supported documents: PDF (up to ~30 MB), JPG/PNG/WEBP/GIF (up to ~5 MB). Convert iPhone HEIC photos to JPG first.

## How it is built
- **LLM for fuzzy work:** document reading (`extract.py`, Claude API with PDF/image input and forced tool-use for structured output), deduction reasoning and review (Agent SDK in `pipeline.py` using the subagents in `.claude/agents/`).
- **Code for numbers:** `calc.py` and `aggregate.py` are deterministic and unit-tested. Figures come from `data/key_figures.json` with a year and a status (`verified`, `reported`, `unverified`); every result lists figures that are not fully verified.
- **Guardrails:** `CLAUDE.md` rules, `.claude/settings.json` permissions, `.claude/hooks/guard.py` (blocks Steuer-ID/IBAN outside `private/`, blocks staging or uploading `private/`), extraction output redacted before saving.

## Privacy
- Everything personal lives in `private/` (git-ignored).
- `extract`/`run` send your documents to the Anthropic API after an explicit confirmation. Skip them if you do not want that; the chat flow and calculators work without uploads.
- Do not paste Steuer-ID or IBAN into chat.

## Layout
```
CLAUDE.md                agent rules
.claude/agents|skills    subagents and workflow skills
.claude/hooks/guard.py   privacy hook
taxhelper/               calc, extract, aggregate, pipeline, CLI
data/key_figures.json    year-tagged figures
knowledge/               checklists, deductions, ELSTER form map
tests/                   unit tests
examples/                fictional sample data
UPDATING.md              yearly refresh checklist
```

## Scope
Employees (Anlage N). Freelance, rental, foreign income and crypto are out of scope.

## Contributing
Update figures with a source link (see UPDATING.md). Never include personal data in PRs.

## License
MIT
