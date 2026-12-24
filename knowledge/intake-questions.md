# Intake protocol (nothing may be skipped)

The master list of questions is `templates/my-tax-data.template.md` (sections A to L, one line per question). The intake is finished only when every line in `private/my-tax-data.md` has an answer, `n/a` or `unknown`. `python -m taxhelper intake-check` lists what is left; run it (or ask the user to run it) before leaving the intake and again before `final-review`.

## How to ask
1. Copy the template to `private/my-tax-data.md` if it does not exist. Work through sections A to L in order. Never skip a section because it "probably does not apply": ask it, and record `n/a` or `none`.
2. At most 4 questions per message. Use the exact wording of the template lines so the answers map one to one. After each batch write the answers into the file.
3. Ask follow-ups whenever an answer is "yes", unclear, or touches a trigger below. Record amounts in EUR, dates as YYYY-MM-DD, and which document proves each item.
4. When the user does not know, write `unknown` and add it to the open items. Do not guess and do not fill gaps with assumptions.
5. After the last section, read back a short summary by section, name every `unknown`, and ask the user to confirm or correct. Then run `intake-check`.
6. Privacy: never ask for Steuer-ID, Steuernummer, IBAN, full address or date of birth in chat. Those are entered in ELSTER only.

## Scope check comes first (section A)
- Any yes to freelance or side business, rental, income or assets abroad (for example interest, rent, dividends or a pension in another country), shares, options, RSUs, crypto, asset sales, severance, inheritance, part-year residence abroad or a pension other than the German statutory pension: stop the detailed work for that item and tell the user it is out of scope or needs a professional, before asking more. A German salary paid into a non-German SEPA account (for example at an online bank or payment service abroad) is not foreign income; interest or funds on that account are asked in the capital-income line.
- Already filed for the year: ask whether a Steuerbescheid arrived and whether this is a correction (Einspruch or amended return) before anything else.

## Follow-up triggers
- Duty to file (§ 46 Abs. 2 EStG): mandatory for example if both spouses had wages with Steuerklasse III/V or IV with Faktor, with several jobs at once, benefits or other untaxed income above 410 EUR, or a Freibetrag in the ELStAM. Steuerklasse III with a spouse without wages is not enough. If mandatory, ask whether the return is already late.
- Married: ask about the spouse in section C in full, including where the spouse lives. If the spouse does not live in Germany or the couple lives permanently separated, joint assessment generally does not apply; say so. Otherwise offer `calc splitting` once a taxable income (zvE) is known.
- Spouse or user received Arbeitslosengeld, Elterngeld, Kurzarbeitergeld or Krankengeld: these raise the tax rate (Progressionsvorbehalt) and may make filing mandatory; record the amounts.
- Several employers, a job change or a long absence: ask each employer's dates and Lohnsteuerbescheinigung, and the commute per employer.
- Company car, Jobticket, Deutschlandticket or employer reimbursements: ask for amounts, because they reduce what can be claimed.
- Commute: one-way kilometres by the shortest road route, office days only (not home office days, vacation or sick days), and the transport used.
- Home office: days worked at home only, and whether another workplace was available that day.
- Work equipment: item, date, gross price and the work-use share.
- Medical, care, funeral and disability costs: ask whether the total is high; they count only above a reasonable burden limit, so amounts and receipts are needed.
- Children: for each child birth date, months in the household, Kindergeld, care and school costs.
- Cleaning, gardening, caretaker, winter service or craftsman items, including those buried in the Nebenkostenabrechnung: ask for labour amounts and proof of bank transfer.
- Supporting relatives (section K): ask one block per person: relationship, country, months, total paid by bank transfer to their own account, their own income and assets, whether they live alone, other supporters, and the documents held. Cash or payments to third parties need a separate note: since 2025 they are not deductible. Then run `calc unterhalt` once per person.
- Remote work abroad (for example from your home country): ask the number of days and the country; wages for those days can be treated differently, so flag it for a professional if more than a few days.
- Tax residence start: if you or your spouse moved to Germany during the year or recently, ask the date; the first year can have special rules and joint assessment depends on both being resident.
- Spouse with religion, income or assets abroad, or not family-insured: ask in full, since they affect church tax, joint assessment and Vorsorgeaufwendungen. Foreign income or assets of the spouse are out of scope.
- Supported relatives: also ask age, health or care need, the account the money was sent from (for example an online bank or transfer service), currency and exchange-rate proof, and that the receiving account is in the supported person's own name.
- Training, first degree or language courses, tax fees, alimony or school fees: ask amounts and proof; classification (Werbungskosten or Sonderausgaben) is decided in `find-deductions`.
- Insurance refunds, bonuses or Krankengeld: they reduce deductible insurance contributions or raise the tax rate; record amounts.
- Earlier-year advance payments, back payments or loss carry-forward: record amounts and refer to the previous Steuerbescheid.
- A child living abroad: ask where and whether Kindergeld is received; rules differ by country.
- Lohnsteuerbescheinigung figures: ask each amount separately and by its name, with the Zeile number only as a hint. Zeile numbers can change between tax years (the 2025 layout changed lines 9 and 10 and the social insurance lines 22 to 27), so confirm the label next to the number on the user's own form. Only Zeile 3 (Bruttoarbeitslohn) and Zeile 4 (Lohnsteuer) were confirmed in sources; treat the other numbers as unverified.
- Transfer services used for the payments: ask for the EUR amounts as shown on the bank statement, and the dates.

## Before leaving the intake
- `intake-check` shows no unanswered lines.
- Every `unknown` is listed as an open item with who or what can resolve it.
- The user has seen the read-back and confirmed it.
- The next step is `check-documents`.

## Document precedence and conflicts
- Documents (Lohnsteuerbescheinigung, Bescheide, payslips) take precedence over typed answers. Never infer facts (for example insurance type or Steuerklasse) from a document layout; read the printed value.
- After the Lohnsteuerbescheinigung figures are in, run `python -m taxhelper crosscheck --doc-steuerklasse N --doc-gross X --doc-lohnsteuer Y ...` (or without `--doc-*` for internal checks). Resolve every CONFLICT with the user before estimating a refund.
- Line labels per document: `knowledge/lohnsteuerbescheinigung-lines.md`.

## Screenshots and photos
- Before sharing an image or screenshot in chat, black out the Steuer-ID, Steuernummer, IBAN, full name and address. Type only the amounts. Files with personal data belong in `private/`.

## Whole sections
- When the user says a whole section does not apply (no medical costs, no household services, no relatives supported), record it with `python -m taxhelper intake-set --section H --all --value "none (user: whole section)"`. Only unanswered lines are filled. Section A (scope) is always asked one question at a time.

## Helpers
- Office days: `python -m taxhelper calc commute-days --year Y --state XX --vacation N --sick N --homeoffice N`. For people mostly at home who know their office days, use `--office N` instead; it returns home-office days and the flat rate. The user confirms the real numbers.
- Commute: `calc commute --docs-file private/documents.md` subtracts the tax-free Jobticket shown on the certificate.
- Work equipment: `calc equipment` with the work share the user states; household items are not work equipment.
- New year: `new-year --year Y --carry` archives last year's files and carries stable answers marked `(from YEAR, confirm)`; `intake-check` lists them until confirmed. Put `tax_year`, `kinderfreibetraege` and `bundesland` into `private/documents.md` so `crosscheck` can check them.
- Taxable income: `python -m taxhelper calc vorsorge --docs-file private/documents.md` for the deductible Vorsorge, then `calc zve --vorsorge N ...`, then `calc refund`.

## Further follow-ups
- Capital income (interest, dividends): always ask German or foreign bank (foreign is out of scope), whether tax was withheld, and any Freistellungsauftrag. German bank, tax withheld: tell the user they may reclaim by declaring it in Anlage KAP (`calc kap`); ask for the bank's Steuerbescheinigung.
- On-call, weekend or holiday work done mainly at home: ask the number of such days. The home-office flat rate may apply to them (`calc homeoffice`); it covers the costs of those days, so a separate internet or phone claim for the same days is not made twice. Ask about a mobile phone used for work.
- Jobticket or employer commute benefit: ask who pays and compare with the Lohnsteuerbescheinigung. Tax-free employer commute benefits reduce the commute deduction (§ 9 Abs. 1 Nr. 4 Satz 5 EStG). Own ticket costs only count above the flat rate.
- Equipment or internet claimed for home use while the user has no home days: ask for the reason and proof (on-call schedule, contract clause, call log). Never invent a work share.
- Do not ask "X or Y?" questions that a bare "yes" or "no" answers. Ask "Which one?" or repeat the answer back and ask the user to confirm.
- Spouses: the Steuerklasse pair must fit (3 with 5, 4 with 4); a non-working spouse may have no class.
- After the Lohnsteuerbescheinigung values are in, put them into `private/documents.md`, then run `crosscheck` and `calc vorsorge --docs-file private/documents.md`.

## Tools for these cases
`calc vorsorge`, `calc kap`, `calc equipment`, `calc estimate` (range with certain versus borderline deductions), `deadline`, `new-year`, `intake-set` (one answer, or `--section X --all` for a whole section the user excluded), `intake-sync`, `read-pdf`, `summary`, `elster-sheet`.
When the template changes, run `python -m taxhelper intake-sync` to add the new questions to an existing file; answer them, then run `intake-check`.
Facts for the estimate (office, vacation and sick days, km, equipment with work share, filing costs, interest, household services and craftsman labour, support for relatives, a spouse's wages, wage replacement such as Elterngeld, the child share of a parent filing alone, single-parent status, childcare, school fees, medical costs, disability, care and a second household) go into `private/inputs.md` (template `templates/inputs.template.md`) exactly as the user stated them; `summary` turns them into the estimate.
