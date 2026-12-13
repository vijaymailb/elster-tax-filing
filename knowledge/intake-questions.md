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
- Any yes to freelance or side business, rental, income or assets abroad (for example interest, rent, dividends or a pension in India), shares, options, RSUs, crypto, asset sales, severance, inheritance, part-year residence abroad or pension income: stop the detailed work for that item and tell the user it is out of scope or needs a professional, before asking more. A German salary paid into a non-German SEPA account such as Wise Belgium is not foreign income; interest or funds on that account are asked in the capital-income line.
- Already filed for the year: ask whether a Steuerbescheid arrived and whether this is a correction (Einspruch or amended return) before anything else.

## Follow-up triggers
- Steuerklasse III, V, or IV with Faktor: filing is generally mandatory; ask which deadline applies and whether the return is already late.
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
- Wise or other transfer services used for the payments: ask for the EUR amounts as shown on the bank statement, and the dates.

## Before leaving the intake
- `intake-check` shows no unanswered lines.
- Every `unknown` is listed as an open item with who or what can resolve it.
- The user has seen the read-back and confirmed it.
- The next step is `check-documents`.
