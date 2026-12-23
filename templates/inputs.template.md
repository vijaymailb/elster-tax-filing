# Inputs for the estimate (copy to private/inputs.md, never commit)

Facts the user stated for this tax year, one per line. `python -m taxhelper summary` reads this file together with
private/documents.md (certificate values) and private/my-tax-data.md (intake). Leave a line empty if it does not
apply. Never guess a value: an empty line is better than an invented one. No Steuer-ID, IBAN or address here.

## Household
- tax_year:
- joint: (yes or no: joint assessment)
- earners: (number of people with wages, usually 1 or 2)
- spouse_gross: (spouse's taxable gross wage if the spouse has wages, else empty)
- spouse_lohnsteuer: (spouse's withheld Lohnsteuer, else empty)
- children: (number of children with Kindergeld or Kinderfreibetrag)
- kindergeld_months: (months per child, 0 to 12)
- church_rate: (0, 0.08 in Bayern and Baden-Wuerttemberg, 0.09 elsewhere)
- private_kv: (yes if you have private health insurance; empty or no for statutory)

## Days and commute
- bundesland: (state for public holidays, e.g. BY)
- office_days: (days you actually travelled to the first workplace)
- vacation_days:
- sick_days:
- home_office_days: (leave empty to compute: working days - office - vacation - sick)
- km_one_way: (shortest road route)
- uses_car: (yes or no; without a car the flat rate is capped)

## Work costs
- filing_costs: (tax software, Lohnsteuerhilfeverein or adviser PAID in this year)
- account_fees: (empty, or 16 for the usual flat amount; counted as borderline)
- other_werbungskosten: (other certain work costs with proof, EUR)
- borderline_werbungskosten: (other borderline work costs, EUR)
- item: (one line per work-equipment item: name=...,gross=...,date=YYYY-MM-DD,share=0..1[,digital][,life=N])

## Sonderausgaben and capital income
- sonderausgaben: (donations, church tax paid and similar, EUR; Vorsorge comes from documents.md)
- kap_interest: (interest or dividends at a German bank, EUR)
- kap_withheld: (tax + Soli + church tax withheld by the bank, from its Steuerbescheinigung; empty = estimated)
- kap_allowance_used: (Sparer-Pauschbetrag used via a Freistellungsauftrag, EUR)
