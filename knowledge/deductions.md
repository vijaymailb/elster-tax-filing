# Deductions for employees (conditions and proof)

Always check figures in key-figures.md. Keep proof for 1 year after receiving the Steuerbescheid at minimum; the Finanzamt can ask for it.

## Werbungskosten (Anlage N)
- Entfernungspauschale: only for actual working days at the first workplace; distance is the shortest road connection, one way. Tax-free employer benefits (Jobticket, travel allowance on the certificate) reduce it; `calc commute --docs-file` subtracts them.
- Home office flat rate: per day worked from home; conditions around having another workplace apply. Verify current rules.
- Arbeitsmittel: laptop, desk, tools used for work. Mixed private/work use needs a work share the user states (never guessed); 10% or less work use is not deductible. Items up to the net limit in key-figures.md are expensed immediately, computer hardware and software as digital assets in the purchase year (BMF letter of 22.02.2022, reported), others over their useful life. Household goods (laundry, kitchen, heaters) are not work equipment. Use `calc equipment`.
- Fortbildung, Bewerbungskosten, Gewerkschaftsbeiträge, doppelte Haushaltsführung (complex, flag).
- The Arbeitnehmer-Pauschbetrag is applied automatically; only itemise if total exceeds it.
- Tax filing costs (tax software, Lohnsteuerhilfeverein fee, Steuerberater, tax books): only the part for the work-related forms counts as Werbungskosten; the part for the private forms is not deductible. Simplification (BMF letter of 21.12.2007, status reported): up to 100 EUR a year in total may be put fully under Werbungskosten. They count in the year they are paid, so software bought in 2027 for the 2026 return goes into the 2027 return. ELSTER itself is free. Proof: invoice and payment.
- Account fees (Kontoführungsgebühren): tax offices commonly accept 16 EUR a year without proof as work-related (administrative practice, not law; status reported); higher amounts need proof of the work share. A borderline item.

## Sonderausgaben
- Kirchensteuer paid, Spenden (receipt; small amounts may be proven by bank statement per current rules), Kinderbetreuungskosten (see sources), Schulgeld (conditions).

## Vorsorgeaufwendungen (Anlage Vorsorgeaufwand)
- Health and care insurance, pension contributions, other insurances. Mostly transmitted electronically by insurers; verify pre-filled values.

## Haushaltsnahe Aufwendungen
- Tenants: the yearly Nebenkostenabrechnung often contains caretaker, cleaning, garden or winter service. Ask the landlord for a statement of the labour share (Bescheinigung nach § 35a EStG).
- Tax reduction (not deduction) on household services and craftsman labour costs. Bank transfer required; cash is not accepted. Only the labour cost portion counts. Check current limits at official sources.

## Unterhalt an bedürftige Angehörige (Anlage Unterhalt, § 33a Abs. 1 EStG), also parents abroad
- Treated as an außergewöhnliche Belastung: reduces taxable income, not a refund amount. Claimed per supported person, per year.
- Conditions: the person is needy (no or little own assets; the Finanzamt checks assets and income), you are legally obliged to support them (parents are), and nobody else has a priority claim on you for the same support.
- Cap per person = Grundfreibetrag of the year (12,096 EUR for 2025, 12,348 EUR for 2026), reduced by the Ländergruppe of the recipient's country of residence: group 1 = full, 2 = 3/4, 3 = 1/2, 4 = 1/4. Look up the country in the BMF list (built into `calc unterhalt --country`); for example a group 4 country gives about 3,024 EUR per person for 2025 (BMF letter of 2 Dec 2025). Siblings who also pay share the cap pro rata.
- The recipient's own income and benefits (pension, rent, interest) reduce the cap once they exceed 624 EUR (also reduced by the group factor for abroad; check this in ELSTER's help or the BMF letter of 15 Oct 2025).
- Payment: since 2025 only bank transfers to the recipient's own account count. Cash, hand-carried money and payments to third parties do not. Money-transfer services are fine if the money lands in the recipient's account and you can show it.
- Proof (all in German or officially translated): your transfer records (statement, transfer confirmations), a signed declaration of the recipient about their income, assets and household, and evidence of their income and assets (pension statements, property or bank documents). Keep everything; the Finanzamt may ask for more.
- Use `python -m taxhelper calc unterhalt --year 2025 --country COUNTRY --paid AMOUNT --own-income AMOUNT`, once per parent. It only computes the cap; whether the person counts as needy is the Finanzamt's decision.
- Salary paid into a non-German account (e.g. an account at an online bank or payment service abroad) is German wage income, not foreign income. It does not change the return.

## Joint filing for spouses (Zusammenveranlagung, Splitting)
- Married couples (and registered partners) can choose joint assessment (§ 26b EStG) or two separate assessments (§ 26a EStG). Conditions: both are fully tax-liable in Germany (German residence), and they do not live permanently separated. A spouse living outside Germany generally does not qualify (EU/EEA exceptions exist); ask where the spouse lives before anything else.
- With joint assessment the tax is twice the tax on half the joint taxable income (Splitting). With one earner and a non-working spouse this is usually clearly better than filing alone. Use `python -m taxhelper calc splitting --year YEAR --zve-joint AMOUNT` to compare; it needs the taxable income (zvE), not the gross salary. Take it from a previous Steuerbescheid or ELSTER's estimate.
- The calculator is an approximation of tariff income tax only (no Solidaritätszuschlag, Kirchensteuer or Progressionsvorbehalt). ELSTER's own calculation is authoritative.
- Allowances double: Grundfreibetrag (24,192 EUR for 2025), Sonderausgaben-Pauschbetrag (72 EUR). The Arbeitnehmer-Pauschbetrag applies per person with wage income. A non-working spouse has no Werbungskosten.
- Income of the spouse that is not taxed but raises your rate (Progressionsvorbehalt: e.g. Arbeitslosengeld, Elterngeld, Kurzarbeitergeld, Krankengeld) must be declared. Ask for it. Mini-jobs, small side income or interest of the spouse must also be declared.
- Duty to file (§ 46 Abs. 2 EStG): mandatory if both spouses had wages and one was in Steuerklasse V or VI, or both in IV with Faktor. Steuerklasse III with a spouse without wages is no reason by itself. Joint filing is also the default if the couple makes no other choice (§ 26 Abs. 3 EStG; verify).
- In the return, both spouses' data go into the Hauptvordruck; each spouse with wage income gets their own Anlage N. Support for the spouse's own parents is claimed per person in Anlage Unterhalt like your own parents.

## Kinder (Anlage Kind)
- Kindergeld vs Kinderfreibetrag is checked automatically by the Finanzamt (Günstigerprüfung). Enter child data and months correctly.

## Red flags to escalate to a professional
Freelance work, side business, rental, foreign income (income earned abroad; a salary paid into a foreign bank account is not), interest or gains from accounts and funds held abroad, selling assets, crypto, separation/divorce, inheritance.

## Home-office flat rate and on-call work (§ 4 Abs. 5 Nr. 6c EStG, read 2026)
6 EUR per calendar day, at most 1,260 EUR a year, for days on which the work is mainly done at home and no first workplace is visited. If no other workplace is permanently available, the flat rate is also allowed on days with work elsewhere. It is for the whole professional activity of that day, so a separate claim for internet or phone costs of the same days is not made twice. Work equipment (monitor, keyboard) is separate; items up to 800 EUR net can be deducted in full in the year of purchase, only for the work share.

## Employer commute benefits
Tax-free employer benefits for the commute (for example a Jobticket) reduce the commute deduction (§ 9 Abs. 1 Nr. 4 Satz 5 EStG). Use the amount on the Lohnsteuerbescheinigung. Own public transport costs count only if they exceed the flat rate (§ 9 Abs. 2 Satz 2).

## Capital income already taxed by a German bank
Tax is withheld at 25% plus Soli. With the Sparer-Pauschbetrag (1,000 EUR, 2,000 EUR joint) unused, declaring the income in Anlage KAP can refund tax withheld (§ 32d Abs. 4 EStG). Needs the bank's Steuerbescheinigung. Foreign banks are out of scope.

## Families, health and second household (figures in key-figures.md)
- Entlastungsbetrag für Alleinerziehende (§ 24b EStG): child registered in the household, not eligible for Splitting, no other adult in the household. Use `calc family`.
- Kinderbetreuungskosten (§ 10 Abs. 1 Nr. 5): child under 14 (or disabled before 25), invoice and bank transfer. Not for lessons, sport, leisure or meals.
- Schulgeld (§ 10 Abs. 1 Nr. 9): recognised private school in the EU/EEA or a German school abroad; not for boarding, care or meals.
- Krankheitskosten (§ 33): necessary, unreimbursed, with prescription or certificate; only the part above the zumutbare Belastung counts. Collect all receipts of a year. Use `calc medical`.
- Behinderten-Pauschbetrag and Pflege-Pauschbetrag (§ 33b): official notice of the degree or care grade. A child's allowance can be transferred to the parents, half each by default. Use `calc disability`.
- Doppelte Haushaltsführung (§ 9 Abs. 1 Nr. 5): own main home elsewhere with a share in the living costs, second home for work. Use `calc second-home`, also abroad (2,000 EUR per month from 2026; meal rates from the BMF list).
- Reisekosten (§ 9 Abs. 1 Nr. 4a, 5a, Abs. 4a): trips away from home and the first workplace, minus tax-free employer payments. Log with date, place, reason and hours. Use `calc business-trip`.
- Gewerkschaftsbeiträge: from 2026 on top of the Pauschbetrag (§ 9a Satz 3), so they count even with low other work costs.
- Realsplitting (§ 10 Abs. 1a Nr. 1): alimony to a divorced or separated spouse; needs Anlage U signed by the recipient, who pays tax on it. Use `calc alimony`.
- Erstausbildung (§ 10 Abs. 1 Nr. 7): first training or degree, max 6,000 EUR; a second training is Werbungskosten. Use `calc training`.

## Statutory pension (Anlage R, § 22 Nr. 1)
- The taxable share depends on the start year; the tax-free amount in EUR is fixed from the year after the start (last Steuerbescheid). Use `calc pension`. Company, civil-service, Riester, private and foreign pensions: refer to a professional.
