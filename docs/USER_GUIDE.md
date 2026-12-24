# User guide: from documents to a filled-in ELSTER return

For employees in Germany. Deutsche Fassung: [BENUTZERHANDBUCH.md](BENUTZERHANDBUCH.md). All examples are fictional. This is a self-help guide, not tax advice; ELSTER and the Finanzamt decide.
Nothing in steps 1 to 8 leaves your computer when you run the commands yourself. If you work through the chat, everything
the agent reads is sent to Anthropic.

## 1. Set up once
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
git config core.hooksPath .githooks
```
Check the setup now, and whenever you use a new copy of the project:
```bash
python -m taxhelper doctor
```
Every line should say OK. CHECK is a hint, for example an older Python that still runs all local commands. FIX means a protection is off or your files are for different years.
In a new terminal, run `source .venv/bin/activate` again before using the commands.

## 2. Start the year
First year:
```bash
cp templates/my-tax-data.template.md private/my-tax-data.md
cp templates/documents.template.md private/documents.md
cp templates/inputs.template.md private/inputs.md
```
Every later year, this archives last year's files and carries over stable answers for you to confirm:
```bash
python -m taxhelper new-year --year 2026 --carry
```

## 3. Read your documents
Put the PDFs in `private/` and run:
```bash
python -m taxhelper read-pdf --year 2026 --write-documents
```
Compare `private/documents.md` with your Lohnsteuerbescheinigung (wage tax certificate). Invoices are listed in
`private/local-extracted.md`, with every item on its own line. Scans without text cannot be read this way.

## 4. Answer the questions
In the chat, say "continue my 2026 intake", or fill in `private/my-tax-data.md` yourself. See what is open:
```bash
python -m taxhelper intake-check
```

## 5. Enter the facts for the estimate
Fill in `private/inputs.md`. Leave a line empty if you do not know the value. A fictional example:
```
- tax_year: 2026
- joint: yes
- children: 1
- kindergeld_months: 12
- wage_replacement: 0
- church_rate: 0
- bundesland: BE
- office_days: 60
- vacation_days: 30
- sick_days: 5
- km_one_way: 20
- uses_car: no
- item: name=Monitor,gross=200,date=2026-02-01,share=1
- household_services: 150
- support: name=Mother,country=India,paid=2400,own_income=0
```

| Situation | Lines to fill in |
|---|---|
| You had more than one employer | in `private/documents.md`: a new `- employer: name` line for each certificate, main job first |
| You or your spouse received Elterngeld, Kurzarbeitergeld, Arbeitslosengeld or Krankengeld | `wage_replacement` |
| You are a single parent, or file alone with children | `single_parent`, `single_parent_months`, `child_share` (0.5 for one parent's share) |
| You paid for childcare (child under 14) or a private school | one `childcare` or `school_fees` line per child |
| You had high medical costs | `medical_costs` (full amount after refunds) |
| Disability, or you care for someone without pay | one `disability` or `care` line per person |
| You keep a second home for work, or went on business trips | `second_home`, `business_trip` (abroad: with the meal rates of the BMF list) |
| You pay union fees | `union_fees` |
| You pay or receive alimony after a divorce or separation | `alimony`, `alimony_received` |
| First training or first degree | `training` |
| You or your spouse receive a state pension | `pension` |
| You pay church tax | `church_rate`; the withheld church tax is deducted automatically |
| Your spouse also earns wages | `spouse_gross`, `spouse_lohnsteuer`, `spouse_soli`, `spouse_kirchensteuer`, `spouse_werbungskosten`, `spouse_vorsorge` |
| You rent and pay for a caretaker, cleaning or garden through the Nebenkostenabrechnung | `household_services` (labour cost only) |
| You employ household help in a minijob | `household_minijob` |
| Your adult child studies or trains away from home | `child_away` |
| A craftsman worked in your home | `craftsman_labour` (labour cost only, paid by bank transfer) |
| You support a parent or another relative | one `support` line per person |
| A German bank withheld tax on interest | `kap_interest`, `kap_withheld`, `kap_allowance_used` |

## 6. Check and estimate
```bash
python -m taxhelper crosscheck
python -m taxhelper summary --year 2026
```
- **CONFLICT:** two of your files disagree. Fix it before you rely on the estimate.
- **CHECK:** something looks unusual or is left out of the estimate.
- **Must I file?** The result names every reason found under § 46 EStG. If it finds none, filing looks voluntary and you have four years; a letter from the Finanzamt always counts more.
- **ASSUMED:** a fact that changes the result a lot is missing. Fill in the line and run `summary` again.

## 7. Create the ELSTER checklist
```bash
python -m taxhelper elster-sheet --year 2026
```
`private/2026-elster-sheet.md` lists what to type into each form. Enter the raw facts as shown; ELSTER does the arithmetic.

## 8. Fill in and send
1. Open the return in ELSTER, load the pre-filled data (Belegabruf) and compare it with your documents.
2. Go through the checklist form by form. In the chat, say "guide me through ELSTER for 2026".
3. Say "check everything" for an independent review of your files.
4. Use ELSTER's "Prüfen", compare its result with the estimate, and send the return yourself.
5. Keep the PDF and the transmission receipt.

## Troubleshooting
| Message | What to do |
|---|---|
| `ModuleNotFoundError` or `pdfplumber is needed` | Activate the environment: `source .venv/bin/activate`, then `pip install -r requirements.txt` |
| `holds values for tax year ...` | The file is from another year. Run `new-year`, or enter this year's certificate |
| `inputs.md: cannot read a number` or `must be yes or no` | Correct that line, or leave it empty |
| `inputs.md: unknown line` | The name is misspelt; compare it with `templates/inputs.template.md` |
| `appears twice in the documents file` | Start each certificate with its own `- employer: name` line |
| `more than the year has` | Office, home-office, vacation and sick days overlap; correct them |
| `cannot read the date` | Use `2026-03-16` or `16.03.2026` |
| `BLOCKED ...` when you commit | A personal file or number is staged. Run `git restore --staged FILE` |
| `No figures for tax year ...` | The year is not covered yet; see `UPDATING.md` |
