# German Tax Helper (elster-tax-filing)

A Claude-powered helper for employees in Germany preparing their income tax return (Einkommensteuererklärung). You file yourself in ELSTER.

Not tax advice. Not a replacement for a Steuerberater or Lohnsteuerhilfeverein. This is a free, open-source project; it does not offer tax services, and you remain responsible for your own return. Check amounts against official sources before submitting.

**New here?** Follow the step-by-step [user guide](docs/USER_GUIDE.md), also [auf Deutsch](docs/BENUTZERHANDBUCH.md). Changes per version are in the [changelog](CHANGELOG.md).

## What it can do
- **Tax years 2023 to 2026:** deadlines for each year (mandatory filers and the 4-year voluntary window, moved off weekends and holidays), year-specific figures and the correct income tax tariff for each.
- **Intake and scoping:** interviews you about your year, screens for out-of-scope situations first, and shows deadline status (regular, with advisor, voluntary-filing window, late-filing penalty). A new year can carry over answers that rarely change, for you to confirm.
- **Document reading on your computer:** `read-pdf` reads the Lohnsteuerbescheinigung printout and shop invoices from text PDFs locally; nothing is uploaded. Scans and photos can be read with the Claude API (`extract`) after you confirm. Anything uncertain is listed for manual review.
- **Documents check:** compares what you have with what you need and says where to get the rest (employer, insurer, ELSTER Belegabruf, bank).
- **Deductions with conditions and proof:** Werbungskosten, Sonderausgaben, Vorsorgeaufwendungen, haushaltsnahe Aufwendungen, Kinder, Spenden, grouped by ELSTER Anlage.
- **Calculators (deterministic, unit-tested):** commute allowance (minus a tax-free Jobticket), home-office flat rate and home-office days, work equipment (GWG limit, digital assets, AfA, work share), itemised Werbungskosten versus the Pauschbetrag, Vorsorge from the certificate, taxable income with the Kindergeld versus Kinderfreibetrag check, capital income taxed by a German bank (Anlage KAP), single-parent relief, childcare and school fees, medical costs above your own burden, disability and care allowances, a second household and business trips (Germany and abroad), union fees, alimony, first training or degree, state pensions, household help, services and craftsman tax reduction, children in training away from home, and maintenance for needy relatives including abroad.
- **One-step estimate:** `summary` runs every calculator from your files and writes a refund range with sensitivity (office days, per 100 EUR of deductions) and a list of open items. It covers several employers, a second earner, single parents and parents filing alone, childcare, school fees, medical costs, disability, a second household, wage replacement (Elterngeld, Kurzarbeitergeld and similar), church tax, household services, craftsmen and support for relatives, and marks every important fact that is missing as ASSUMED. It is an approximation, not a promise.
- **Joint filing:** explains Zusammenveranlagung and its conditions, asks about the spouse's residence and income, and compares joint (Splitting) with separate assessment.
- **Your situation:** a German salary paid into a non-German SEPA account is treated as normal wage income; support for parents abroad is handled in Anlage Unterhalt.
- **ELSTER sheet, walkthrough and final review:** `elster-sheet` writes a tick-box list of what to type into which form; then an independent check of your prepared figures before you submit.
- **Privacy checks:** a git pre-commit hook and a CI step block committing personal files, PDFs, images, Word files, a Steuer-ID or an IBAN.

## What it cannot do
- It does not log in to ELSTER, file, or submit anything, and it cannot see your ELSTER screen. You enter and send everything yourself.
- Its refund figures are estimates. They include wage replacement such as Elterngeld (Progressionsvorbehalt) when you enter it, but not Tarifermäßigungen or other special cases, and the Finanzamt's assessment decides. Deduction results reduce taxable income; they are not refund amounts.
- Joint filing does not apply if your spouse does not live in Germany; it will tell you to check with a professional.
- It does not decide legal questions for you, such as whether a relative counts as needy or whether you must file. The Finanzamt decides.
- No help with freelance or trade income, rental (Anlage V), income earned abroad, capital gains beyond Sparerpauschbetrag questions, crypto, inheritance or company shares. Interest or fund income from foreign accounts is flagged, not handled.
- Not calculated: company and civil-service pensions, Riester, private annuities, pensions from abroad and the relief for people over 64 (Altersentlastungsbetrag). Meal rates abroad must be taken from the yearly BMF list. Private health insurance is handled in `calc vorsorge --private-kv` (and `private_kv: yes` in `private/inputs.md`) as a rough estimate; the insurer's certificate and ELSTER decide.
- Tax years 2023 to 2026 only (earlier years differ, e.g. the home office flat rate). The income tax tariff and the Grundfreibetrag are verified from the statute for all four years. Other figures are marked `verified`, `reported` or `unverified`; every calculator result lists the ones not fully verified. Maintenance abroad accepts any country (German or English name, full BMF list for 2024 to 2026); 2026 groups are assumed equal to 2025, and for 2023 pass `--group` yourself.
- It does not translate documents. Foreign documents must be in German or officially translated.

## The intake: every question is asked
The agent works through the 107 questions of `templates/my-tax-data.template.md` (sections A to L: scope check, personal basics, spouse, employment, work costs, insurance, donations, medical, household services, children, support for relatives, documents), at most 4 at a time, and records each answer in `private/my-tax-data.md`. An answer, `n/a` or `unknown` is required for every line, and the protocol with follow-up rules is in `knowledge/intake-questions.md`. When you say a whole section does not apply, it can be recorded in one step (never for the scope section A). Check what is still open any time:
```bash
python -m taxhelper intake-check      # unanswered, carried-over-to-confirm and "unknown" questions; exits 1 while any are open
python -m taxhelper intake-set --section H --all --value "none (user: whole section)"   # whole section, only unanswered lines
python -m taxhelper new-year --year 2026 --carry   # archive last year's files, carry stable answers for confirmation
```

## Two ways to use it
**1. Chat (no code):** open this folder in Claude Code or Cowork and say "start my tax return for 2026".

**2. Python:**
Needs Python 3.10+ (calculators alone run on 3.9). On Windows use `python` instead of `python3`.
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
git config core.hooksPath .githooks    # once: blocks committing private/ files, PDFs, Steuer-ID or IBAN

# Local flow: nothing leaves your computer
cp templates/my-tax-data.template.md private/my-tax-data.md   # intake answers
cp templates/documents.template.md   private/documents.md     # certificate values (tax_year first)
cp templates/inputs.template.md      private/inputs.md        # days, km, equipment, filing costs
python -m taxhelper doctor                                     # setup check
python -m taxhelper read-pdf --year 2026 --write-documents     # PDFs in private/ -> private/local-extracted.md; fills empty lines only
python -m taxhelper crosscheck                                 # conflicts between answers and documents
python -m taxhelper summary --year 2026                        # -> private/2026-summary.md (range, sensitivity, open items)
python -m taxhelper elster-sheet --year 2026                   # -> private/2026-elster-sheet.md (what to type where)
```
Flow with the Claude API (scans and photos, agent review):
```bash
export ANTHROPIC_API_KEY=...            # your own key
# If the agent step says the Claude Code CLI is missing: npm install -g @anthropic-ai/claude-code
mkdir -p private/inbox                  # drop redacted scans or photos here
python -m taxhelper run --year 2026     # extract -> aggregate -> agent review -> private/report.md
python -m taxhelper extract             # or step by step: documents -> private/extracted/*.json (asks before upload)
python -m taxhelper aggregate --year 2026
```
Single calculators:
```bash
python -m taxhelper calc commute --year 2026 --km 18 --days 190 --docs-file private/documents.md   # minus Jobticket
python -m taxhelper calc commute-days --year 2026 --state BY --vacation 30 --sick 5 --office 50    # home-office days
python -m taxhelper calc homeoffice --year 2025 --days 60
python -m taxhelper calc equipment --year 2026 --item "name=Monitor,gross=200,date=2026-02-01,share=1"
python -m taxhelper calc compare --year 2025 --commute 1300 --homeoffice 360 --other 240
python -m taxhelper calc vorsorge --year 2026 --docs-file private/documents.md
python -m taxhelper calc kap --year 2026 --interest 300 --joint
python -m taxhelper calc household --year 2025 --handwerker 420
python -m taxhelper calc family --year 2026 --single-parent --children 1 --childcare 3000 --school-fees 2400
python -m taxhelper calc medical --year 2026 --costs 3500 --income 45000 --children 1     # part above your own burden
python -m taxhelper calc disability --year 2026 --person name=Me,degree=50 --care name=Mother,grade=3
python -m taxhelper calc second-home --year 2026 --months 12 --rent 900 --trips 40 --km 300   # doppelte Haushaltsführung
python -m taxhelper calc business-trip --year 2026 --km 500 --lodging 200 --full-days 2 --partial-days 4 --breakfasts 2
python -m taxhelper calc alimony --year 2026 --paid 6000
python -m taxhelper calc training --year 2026 --costs 3000          # first training or degree
python -m taxhelper calc pension --year 2026 --amount 12000 --start 2026
python -m taxhelper calc tax --year 2026 --zve 50000                                     # tariff income tax, one person
python -m taxhelper calc zve --year 2026 --gross 60000 --vorsorge 9000 --children 1      # rough taxable income, child check
python -m taxhelper calc refund --year 2025 --zve 44000 --lohnsteuer 8900 --soli 0   # rough refund estimate; add --joint for Splitting
python -m taxhelper calc splitting --year 2025 --zve-joint 60000                          # joint vs separate (spouse not working)
python -m taxhelper calc unterhalt --year 2025 --country COUNTRY --paid 2400 --own-income 0   # one parent; run once per person
python -m taxhelper deadline --year 2026 --mandatory --state BY
```
Tests: `python -m unittest discover -s tests -t .`

Supported documents: `read-pdf` needs PDFs with a text layer (for example the employer's certificate printout or an online-shop invoice). `extract` takes PDF (up to ~30 MB) and JPG/PNG/WEBP/GIF (up to ~5 MB); convert iPhone HEIC photos to JPG first.

## Tool reference
- `read-pdf` reads the certificate by the printed label next to each value (line numbers change between years) and invoices (date, total, every item with its amount, a household or possible-work-equipment hint). `--write-documents` fills only empty lines of `private/documents.md`, never overwrites, reports conflicts and refuses a certificate from another year.
- `summary` reads `private/inputs.md`, `private/documents.md` and `private/my-tax-data.md`; a missing fact becomes an open item. Missing household facts (joint, children, Kindergeld months, church tax) and missing certificate lines are marked ASSUMED in the result; unreadable, negative or misspelt lines are errors. Spouse wages, household services, craftsmen and support for relatives have their own lines in the template. Filing costs count up to 100 EUR (simplification rule, reported); account fees and equipment are borderline.
- `elster-sheet` lists raw facts as ELSTER asks for them (days, km, the Jobticket amount, which ELSTER subtracts itself) for Hauptvordruck, Anlage N (one per earner), Vorsorgeaufwand, Kind, KAP, Unterhalt, Außergewöhnliche Belastungen and Haushaltsnahe Aufwendungen.
- Several employers: repeat the certificate lines in `private/documents.md` under a new `- employer: name` line; the amounts are added up. The commute covers one workplace; enter the net commute for a second one under `other_werbungskosten`.
- `calc estimate` gives a range with certain versus borderline deductions, Kindergeld versus Kinderfreibetrag, optional KAP and the effect of 100 EUR more deductions.
- `calc zve` rough taxable income with the Kindergeld versus Kinderfreibetrag check; `calc refund --kindergeld-addback` for the result.
- `deadline` filing deadline status; a deadline on a weekend or public holiday moves to the next working day (§ 108 Abs. 3 AO); `--state XX` adds the Bundesland's holidays.
- `new-year` archives `private/my-tax-data.md`, `private/documents.md` and `private/inputs.md` by year and starts new ones; `--carry` copies answers that rarely change (marriage, children's birth dates, church tax), marked for confirmation. `intake-sync` adds new template questions to an old file; `intake-set` records one answer or a whole section.
- `crosscheck` compares your typed answers with your documents (documents win) and with `private/inputs.md`: a documents file from another tax year, Steuerklasse and amounts, a Kinderfreibetrag count on the certificate that does not match your children, a Kindergeld amount that does not fit the year's rate, a Bundesland mismatch, children's birth dates, equipment or internet claims without home days, commute-benefit conflicts and implausible certificate lines.
- `doctor` checks the setup: Python, PDF reader, git hooks switched on, `private/` ignored, all files for the same tax year, figures up to date. Run it after cloning and at the start of each year.
- `summary` also names every reason it finds why you must file (§ 46 EStG). Steuerklasse 3 alone is none; it counts when both spouses had wages.
- `pii-scan` checks tracked (or with `--staged`, staged) files for personal data; `figures-check` reports missing figures or deadlines for this or last year.

## How it is built
- **Code for numbers:** `calc.py`, `summary.py`, `aggregate.py` and `local_extract.py` are deterministic and unit-tested. Figures come from `data/key_figures.json` and deadlines from `data/deadlines.json`, each with a year and a status; every result lists figures that are not fully verified.
- **LLM for fuzzy work:** reading scans and photos (`extract.py`, Claude API with PDF/image input and forced tool-use for structured output), deduction reasoning and review (Agent SDK in `pipeline.py` using the subagents in `.claude/agents/`).
- **Guardrails:** `CLAUDE.md` rules, `.claude/settings.json` permissions, `.claude/hooks/guard.py` (agent), `.githooks/pre-commit` and the CI scan (git), extraction output redacted before saving.

## Privacy and guardrails

### What leaves your computer
- Anything you attach, paste or screenshot in chat, and anything the agent reads from a file, is sent to Anthropic. The same applies to `extract` and `run`.
- The tool's automatic redaction only cleans what it **saves** (`private/extracted/*.json`). The original file is sent in full. **Black out your Steuer-ID, IBAN, address, date of birth and the employer's Steuernummer before sharing or dropping a file in `private/inbox/`.** Keep amounts, Steuerklasse and tax year visible.
- Nothing is sent by the local commands: `calc`, `summary`, `elster-sheet`, `read-pdf`, `crosscheck`, `deadline`, the `intake-*` commands, `aggregate`, `pii-scan`, `doctor` and `figures-check`.
- Your `ANTHROPIC_API_KEY` stays in your shell environment. `.env` is git-ignored; never commit a key.

### Chat flow (Claude Code or similar)
- Share screenshots in batches of 3-5, sharp and full-page. Ask the agent to show what it read and correct wrong numbers before they are saved to `private/my-tax-data.md`.
- Agent rules (`CLAUDE.md`): it never asks for Steuer-ID, Steuernummer, IBAN or address; never writes personal data outside `private/`; never claims to file or submit anything; never invents figures or facts; flags out-of-scope income early; ends every answer with open items for you.
- Permissions (`.claude/settings.json`): the agent may write only under `private/`; it may run the local `taxhelper` commands (`calc`, `summary`, `elster-sheet`, `read-pdf`, `crosscheck`, `deadline`, `intake-*`, `new-year`, `aggregate`, `pii-scan`, `doctor`, `figures-check`) without asking; the subagents are told exactly which of these they may run; `curl`, `wget`, `git push` and `git add -f` are denied; it may not run `extract` or `run` itself (you run them and confirm); web access is limited to elster.de, bundesfinanzministerium.de, gesetze-im-internet.de and bzst.de.
- Agent hook (`.claude/hooks/guard.py`): blocks writing a Steuer-ID or IBAN of any country (checksum validated) outside `private/`, staging or committing `private/` in any spelling (`private`, `./private`, `private/x`), network commands or Python network libraries used together with `private/`, shell commands containing a Steuer-ID or IBAN unless they only write into `private/`, copying, moving, packing or redirecting `private/` content to another folder, forced `git add`, `git stash --all`, and commits that skip the pre-commit hook.
- Limits: the agent hook and permissions are enforced by Claude Code and the Agent SDK. Other apps may not apply them, so rely on your own care. The hook is pattern-based: a script can still get around it, it does not stop you pasting something into chat, and it does not check files the agent reads.

### Python commands
- `extract` and `run` ask `Send documents ... to the Anthropic API? [y/N]` before anything is uploaded. `--yes` skips the prompt; do not use it unless you have already redacted your files.
- Output goes only to `private/`: `extracted/`, `summary.json`, `extracted-summary.md`, `report.md`, `local-extracted.md`, `YEAR-summary.md` and `YEAR-elster-sheet.md`. Steuer-ID and IBAN patterns are masked in the saved extraction JSON; `read-pdf` never reads name, address or IDs into its output.
- Duplicate scans are counted once and flagged. Documents with low confidence (< 0.7), implausible numbers, missing labour cost, unconfirmed bank transfer, guessed work equipment, no date or another tax year are listed under "Needs manual review". Check those against the originals.

### Git and GitHub
- Everything personal lives in `private/` (git-ignored: `private/*`, plus `*.pdf`, `*.xlsx`, `*.csv`, `.env`). Keep documents inside `private/`; image files outside it are not ignored.
- Enable the pre-commit hook once per clone: `git config core.hooksPath .githooks`. It runs `python -m taxhelper pii-scan --staged` and blocks files under `private/`, PDFs, spreadsheets, Word files, images, e-mails and archives, and any valid Steuer-ID (structure and check digit, with or without spaces) or IBAN (public example IBANs are allowed). A second hook checks the commit message. The hooks cannot recognise names, addresses or amounts, so still look at what you commit. CI runs the same scan on every push.
- Before your first commit, set your identity to your GitHub noreply address with your real numeric ID (GitHub settings, Emails): `git config user.email "<ID>+<username>@users.noreply.github.com"`. A wrong ID can credit commits to another account.
- Run `git status` before every commit and make sure nothing from `private/` appears. Never include personal data in pull requests.

### Limits
- Not tax advice. You file yourself in ELSTER; the tool never submits anything.
- Scope is employees (Anlage N). Freelance, rental, foreign income and crypto are out of scope.
- Check whether you are required to file: it decides your deadline, and late filing can cost at least 25 EUR per month.

## Layout
```
CLAUDE.md                  agent rules
.claude/agents|skills      subagents and workflow skills
.claude/hooks/guard.py     agent privacy hook
.githooks/                 git privacy hooks for files and commit messages (enable with git config core.hooksPath .githooks)
.github/workflows/         tests and personal-data scan on every push; yearly figures reminder
taxhelper/                 calculators, summary, ELSTER sheet, local PDF reading, extraction, checks, CLI
data/                      key_figures.json and deadlines.json, year-tagged with status and sources
templates/                 my-tax-data, documents and inputs templates (copy to private/)
knowledge/                 intake protocol, checklists, deductions, ELSTER form map, figures
private/                   your data, git-ignored (only README.md is tracked)
tests/                     unit tests (fictional data only)
examples/                  fictional sample data
docs/                      step-by-step guide with troubleshooting, English and German
CHANGELOG.md               changes per version
UPDATING.md                yearly refresh checklist
```

## Scope
Employees (Anlage N), also with a state pension in addition or a spouse who receives one, including maintenance for needy relatives at home or abroad (Anlage Unterhalt). A salary paid into a non-German SEPA account is ordinary wage income. Freelance, rental, income earned abroad and crypto are out of scope.

## Contributing
See `CONTRIBUTING.md` (figures need a source link; never include personal data) and `SECURITY.md` for privacy issues. CI runs the tests and the personal-data scan on every push; a scheduled workflow reminds the owner each January to add the new year's figures (`UPDATING.md`).

## License
MIT
