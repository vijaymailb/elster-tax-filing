# Deductions for employees (conditions and proof)

Always check figures in key-figures.md. Keep proof for 1 year after receiving the Steuerbescheid at minimum; the Finanzamt can ask for it.

## Werbungskosten (Anlage N)
- Entfernungspauschale: only for actual working days at the first workplace; distance is the shortest road connection, one way.
- Home office flat rate: per day worked from home; conditions around having another workplace apply. Verify current rules.
- Arbeitsmittel: laptop, desk, tools used for work. Mixed private/work use needs a reasonable work share. Items up to the net limit in key-figures.md are expensed immediately.
- Fortbildung, Bewerbungskosten, Gewerkschaftsbeiträge, doppelte Haushaltsführung (complex, flag).
- The Arbeitnehmer-Pauschbetrag is applied automatically; only itemise if total exceeds it.

## Sonderausgaben
- Kirchensteuer paid, Spenden (receipt; small amounts may be proven by bank statement per current rules), Kinderbetreuungskosten (see sources), Schulgeld (conditions).

## Vorsorgeaufwendungen (Anlage Vorsorgeaufwand)
- Health and care insurance, pension contributions, other insurances. Mostly transmitted electronically by insurers; verify pre-filled values.

## Haushaltsnahe Aufwendungen
- Tax reduction (not deduction) on household services and craftsman labour costs. Bank transfer required; cash is not accepted. Only the labour cost portion counts. Check current limits at official sources.

## Unterhalt an bedürftige Angehörige (Anlage Unterhalt, § 33a Abs. 1 EStG), also parents abroad
- Treated as an außergewöhnliche Belastung: reduces taxable income, not a refund amount. Claimed per supported person, per year.
- Conditions: the person is needy (no or little own assets; the Finanzamt checks assets and income), you are legally obliged to support them (parents are), and nobody else has a priority claim on you for the same support.
- Cap per person = Grundfreibetrag of the year (12,096 EUR for 2025, 12,348 EUR for 2026), reduced by the Ländergruppe of the recipient's country of residence: group 1 = full, 2 = 3/4, 3 = 1/2, 4 = 1/4. India is group 4 (BMF letter of 2 Dec 2025, valid from 2025), so about 3,024 EUR per parent for 2025. Siblings who also pay share the cap pro rata.
- The recipient's own income and benefits (pension, rent, interest) reduce the cap once they exceed 624 EUR (also reduced by the group factor for abroad; check this in ELSTER's help or the BMF letter of 15 Oct 2025).
- Payment: since 2025 only bank transfers to the recipient's own account count. Cash, hand-carried money and payments to third parties do not. Money-transfer services are fine if the money lands in the recipient's account and you can show it.
- Proof (all in German or officially translated): your transfer records (statement, transfer confirmations), a signed declaration of the recipient about their income, assets and household, and evidence of their income and assets (pension statements, property or bank documents). Keep everything; the Finanzamt may ask for more.
- Use `python -m taxhelper calc unterhalt --year 2025 --country india --paid AMOUNT --own-income AMOUNT`, once per parent. It only computes the cap; whether the person counts as needy is the Finanzamt's decision.
- Salary paid into a non-German account (e.g. a Belgian Wise account) is German wage income, not foreign income. It does not change the return.

## Kinder (Anlage Kind)
- Kindergeld vs Kinderfreibetrag is checked automatically by the Finanzamt (Günstigerprüfung). Enter child data and months correctly.

## Red flags to escalate to a professional
Freelance work, side business, rental, foreign income (income earned abroad; a salary paid into a foreign bank account is not), interest or gains from accounts and funds held abroad, selling assets, crypto, separation/divorce, inheritance.
