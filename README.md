# German Tax Helper (elster-tax-filing)

A Claude-powered helper for employees in Germany preparing their income tax return (Einkommensteuererklärung). You file yourself in ELSTER.

Not tax advice. Not a replacement for a Steuerberater or Lohnsteuerhilfeverein. This is a free, open-source project; it does not offer tax services, and you remain responsible for your own return. Check amounts against official sources before submitting.

## What it can do
- **Tax years 2023 to 2026:** deadlines for each year (mandatory filers and the 4-year voluntary window), year-specific figures and the correct income tax tariff for each.
- **Intake and scoping:** interviews you about your year, screens for out-of-scope situations first, and shows deadline status (regular, with advisor, voluntary-filing window, late-filing penalty).
- **Document reading:** extracts figures from a Lohnsteuerbescheinigung (gross wage, tax withheld, Steuerklasse, social insurance shares, Kurzarbeitergeld and similar), invoices and receipts, donation receipts, insurance statements and maintenance transfer proofs (PDF or image). Duplicate scans are counted once, and anything uncertain is listed for manual review.
- **Documents check:** compares what you have with what you need and says where to get the rest (employer, insurer, ELSTER Belegabruf, bank).
- **Deductions with conditions and proof:** Werbungskosten, Sonderausgaben, Vorsorgeaufwendungen, haushaltsnahe Aufwendungen, Kinder, Spenden, grouped by ELSTER Anlage.
- **Calculators (deterministic, unit-tested):** commute allowance, home office flat rate, itemised Werbungskosten versus the Pauschbetrag, household and craftsman tax reduction, and maintenance for needy relatives including abroad (country-group reduction, recipient's own income, siblings sharing the cap, bank-transfer rule).
- **Refund estimate:** `calc refund` estimates the refund or additional payment from a taxable income and the amounts withheld (tariff tax, Soli with its Freigrenze, church tax). It is an approximation, not a promise.
- **Joint filing:** explains Zusammenveranlagung and its conditions, asks about the spouse's residence and income, and compares joint (Splitting) with separate assessment from your taxable income, as an approximation of tariff income tax.
- **Your situation:** a German salary paid into a non-German SEPA account is treated as normal wage income; support for parents abroad is handled in Anlage Unterhalt.
- **ELSTER walkthrough and final review:** form by form, which number goes where and common mistakes; then an independent check of your prepared figures before you submit.

## What it cannot do
- It does not log in to ELSTER, file, or submit anything, and it cannot see your ELSTER screen. You enter and send everything yourself.
- It does not calculate your actual tax bill or refund. Deduction results reduce taxable income and are not refund amounts, and the joint-vs-separate comparison covers tariff income tax only (no Solidaritätszuschlag, Kirchensteuer or Progressionsvorbehalt) and needs your taxable income as input.
- Joint filing does not apply if your spouse does not live in Germany; it will tell you to check with a professional.
- It does not decide legal questions for you, such as whether a relative counts as needy or whether you must file. The Finanzamt decides.
- No help with freelance or trade income, rental (Anlage V), income earned abroad, capital gains beyond Sparerpauschbetrag questions, crypto, inheritance or company shares. Interest or fund income from foreign accounts is flagged, not handled.
- Vorsorgeaufwendungen, Kinder and doppelte Haushaltsführung get guidance only, with no calculator.
- Tax years 2023 to 2026 only (earlier years differ, e.g. the home office flat rate). The income tax tariff and the Grundfreibetrag are verified from the statute for all four years. Other figures come mostly from consumer guides, not statute texts, and are marked `reported` or `unverified`; every calculator result lists them. Maintenance abroad accepts any country (German or English name, full BMF list for 2024 to 2026); 2026 groups are assumed equal to 2025, and for 2023 pass `--group` yourself.
- It does not translate documents. Foreign documents must be in German or officially translated.

## The intake: every question is asked
The agent works through the 107 questions of `templates/my-tax-data.template.md` (sections A to L: scope check, personal basics, spouse, employment, work costs, insurance, donations, medical, household services, children, support for relatives, documents), at most 4 at a time, and records each answer in `private/my-tax-data.md`. An answer, `n/a` or `unknown` is required for every line, and the protocol with follow-up rules is in `knowledge/intake-questions.md`. Check what is still open any time:
```bash
python -m taxhelper intake-check      # lists unanswered and "unknown" questions, exits 1 while any are unanswered
```

## Two ways to use it
**1. Chat (no code):** open this folder in Claude Code or Cowork and say "start my tax return for 2025".
**2. Automation (Python):**
Needs Python 3.10+ (calculators alone run on 3.9). On Windows use `python` instead of `python3`.
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
git config core.hooksPath .githooks    # once: blocks committing private/ files, PDFs, Steuer-ID or IBAN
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
python -m taxhelper calc refund --year 2025 --zve 44000 --lohnsteuer 8900 --soli 0   # rough refund estimate; add --joint for Splitting
python -m taxhelper calc splitting --year 2025 --zve-joint 60000                          # joint vs separate (spouse not working)
python -m taxhelper calc unterhalt --year 2025 --country COUNTRY --paid 2400 --own-income 0   # one parent; any country by German or English name; run once per person
```
Tests: `python -m unittest discover -s tests -t .`

Supported documents: PDF (up to ~30 MB), JPG/PNG/WEBP/GIF (up to ~5 MB). Convert iPhone HEIC photos to JPG first.

## How it is built
- **LLM for fuzzy work:** document reading (`extract.py`, Claude API with PDF/image input and forced tool-use for structured output), deduction reasoning and review (Agent SDK in `pipeline.py` using the subagents in `.claude/agents/`).
- **Code for numbers:** `calc.py` and `aggregate.py` are deterministic and unit-tested. Figures come from `data/key_figures.json` with a year and a status (`verified`, `reported`, `unverified`); every result lists figures that are not fully verified.
- **Guardrails:** `CLAUDE.md` rules, `.claude/settings.json` permissions, `.claude/hooks/guard.py` (blocks Steuer-ID/IBAN outside `private/`, blocks staging or uploading `private/`), extraction output redacted before saving.

## Privacy and guardrails

### What leaves your computer (both ways of using it)
- Anything you attach, paste or screenshot in chat, and anything the agent reads from a file, is sent to Anthropic. The same applies to `extract` and `run`.
- The tool's automatic redaction only cleans what it **saves** (`private/extracted/*.json`). The original file is sent in full. **Black out your Steuer-ID, IBAN, address, date of birth and the employer's Steuernummer before sharing or dropping a file in `private/inbox/`.** Keep amounts, Steuerklasse and tax year visible.
- Nothing is sent if you only use the calculators (`calc`) and `aggregate`: they run locally.
- Your `ANTHROPIC_API_KEY` stays in your shell environment. `.env` is git-ignored; never commit a key.

### Chat flow (Claude Code or similar)
- Share screenshots in batches of 3-5, sharp and full-page. Ask the agent to show what it read and correct wrong numbers before they are saved to `private/my-tax-data.md`.
- Agent rules (`CLAUDE.md`): it never asks for Steuer-ID, Steuernummer, IBAN or address; never writes personal data outside `private/`; never claims to file or submit anything; never invents figures; flags out-of-scope income early; ends every answer with open items for you.
- Permissions (`.claude/settings.json`): the agent may write only under `private/`; it may run the `taxhelper` calculators and checks (`calc`, `crosscheck`, `deadline`, `intake-*`, `new-year`, `aggregate`) without asking; the subagents are told exactly which of these they may run; `curl`, `wget`, `git push` and `git add -f` are denied; it may not run `extract` or `run` itself (you run them and confirm); web access is limited to elster.de, bundesfinanzministerium.de, gesetze-im-internet.de and bzst.de.
- Hook (`.claude/hooks/guard.py`): blocks writing a Steuer-ID or IBAN of any country (checksum validated) outside `private/`, staging or committing `private/` in any spelling (`private`, `./private`, `private/x`), network commands or Python network libraries used together with `private/`, and shell commands containing a Steuer-ID or IBAN unless they only write into `private/`.
- Limits: the hook and permissions are enforced by Claude Code and the Agent SDK. Other apps may not apply them, so rely on your own care. The hook is pattern-based (it does not stop you pasting something into chat) and does not check files the agent reads.

### Python commands
- `extract` and `run` ask `Send documents ... to the Anthropic API? [y/N]` before anything is uploaded. `--yes` skips the prompt; do not use it unless you have already redacted your files.
- Only PDF, JPG, PNG, WEBP and GIF are sent. Other files are listed as unsupported and skipped. Size limits apply (PDF ~30 MB, images ~5 MB).
- Output goes only to `private/extracted/`, `private/summary.json`, `private/extracted-summary.md` and `private/report.md`. Steuer-ID and IBAN patterns are masked in the saved JSON.
- Duplicate scans are counted once and flagged. Documents with low confidence (< 0.7), implausible numbers, missing labour cost or unconfirmed bank transfer are listed under "Needs manual review". Check those against the originals.
- Figures come from `data/key_figures.json` with a status (`verified`, `reported`, `unverified`); every calculator result lists the ones that are not fully verified.

### Git and GitHub
- Everything personal lives in `private/` (git-ignored: `private/*`, plus `*.pdf`, `*.xlsx`, `*.csv`, `.env`). Keep documents inside `private/`; image files outside it are not ignored.
- Before your first commit, set your identity to your GitHub noreply address with your real numeric ID (GitHub settings, Emails): `git config user.email "<ID>+<username>@users.noreply.github.com"`. A wrong ID can credit commits to another account.
- Run `git status` before every commit and make sure nothing from `private/` appears. Never include personal data in pull requests.
- Enable the pre-commit hook once per clone: `git config core.hooksPath .githooks`. It runs `python -m taxhelper pii-scan --staged` and blocks files under `private/`, PDFs and spreadsheets, and any valid Steuer-ID or IBAN (public example IBANs are allowed). CI runs the same scan on every push.

### Limits
- Not tax advice. You file yourself in ELSTER; the tool never submits anything.
- Scope is employees (Anlage N). Freelance, rental, foreign income and crypto are out of scope.
- Check whether you are required to file: it decides your deadline, and late filing can cost at least 25 EUR per month.

## Layout
```
CLAUDE.md                agent rules
.claude/agents|skills    subagents and workflow skills
.claude/hooks/guard.py   privacy hook
taxhelper/               calc, laender (country groups), extract, aggregate, pipeline, CLI
data/key_figures.json    year-tagged figures
knowledge/               checklists, deductions, ELSTER form map
tests/                   unit tests
examples/                fictional sample data
UPDATING.md              yearly refresh checklist
```

## Scope
Employees (Anlage N), including maintenance for needy relatives at home or abroad (Anlage Unterhalt). A salary paid into a non-German SEPA account is ordinary wage income. Freelance, rental, income earned abroad and crypto are out of scope.

## Contributing
See `CONTRIBUTING.md` (figures need a source link; never include personal data) and `SECURITY.md` for privacy issues. CI runs the tests on every push.

## License
MIT

## More helpers
- `calc zve` rough taxable income with the Kindergeld vs Kinderfreibetrag check; `calc refund --kindergeld-addback` for the result.
- `calc commute-days` office days from working days, Bundesland holidays and absences.
- `crosscheck` finds conflicts between your typed answers and your documents (documents win).
- Privacy: black out Steuer-ID, IBAN, name and address before sharing any screenshot; typed amounts are enough.

## One-step estimate and ELSTER sheet
- `python -m taxhelper read-pdf --year Y [--write-documents]` reads the Lohnsteuerbescheinigung printout and shop invoices on your computer (needs `pdfplumber`); nothing is uploaded. Scans without text still need `extract`.
- Fill `private/inputs.md` (template `templates/inputs.template.md`) with your days, km, equipment and filing costs, then `python -m taxhelper summary --year Y` writes `private/Y-summary.md`: all calculators, refund range, sensitivity and open items.
- `python -m taxhelper elster-sheet --year Y` writes `private/Y-elster-sheet.md`, a checklist of what to type into which ELSTER form.
- `python -m taxhelper figures-check` reports missing figures for this or last year; a scheduled GitHub workflow runs it every January.

## Scenario tools
- `calc vorsorge` deductible pension, health and care contributions from the Lohnsteuerbescheinigung (values from `private/documents.md`).
- `calc kap` capital income already taxed by a German bank: refund from declaring it in Anlage KAP.
- `calc estimate` a refund range with certain versus borderline deductions, Kindergeld versus Kinderfreibetrag and optional KAP.
- `deadline` filing deadline status for a tax year (data is reported, verify). A deadline on a weekend or public holiday moves to the next working day (§ 108 Abs. 3 AO); add `--state XX` for your Finanzamt's Bundesland holidays.
- `new-year`, `intake-sync`, `intake-set` start a new year, add new template questions to an old file, and record one answer. `new-year` also archives `private/documents.md`; `--carry` copies answers that rarely change (marriage, children's birth dates, church tax) marked for confirmation.
- `calc equipment` work equipment: GWG limit, digital assets, AfA and the work share you state.
- `calc commute` subtracts the tax-free Jobticket (`--docs-file` or `--employer-benefit`); `calc commute-days --office N` gives home-office days and the flat rate.
- `crosscheck` also flags a documents file from another tax year, a Kinderfreibetrag count on the certificate that does not match your children, a Kindergeld amount that does not fit the year's rate, a Bundesland mismatch, children's birth dates, equipment or internet claims without home days, commute-benefit conflicts and implausible certificate lines.
