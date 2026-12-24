# Inputs for the estimate (copy to private/inputs.md, never commit)

Facts the user stated for this tax year, one per line. `python -m taxhelper summary` reads this file together with
private/documents.md (certificate values) and private/my-tax-data.md (intake). Leave a line empty if it does not
apply. Never guess a value: an empty line is better than an invented one. No Steuer-ID, IBAN or address here.

## Household
- tax_year:
- joint: (yes or no: joint assessment)
- earners: (number of people with wages, 1 or 2)
- spouse_gross: (spouse's taxable gross wage if the spouse has wages, else empty; the same for the spouse lines below)
- spouse_lohnsteuer: (spouse's withheld Lohnsteuer)
- spouse_soli: (spouse's withheld Soli)
- spouse_kirchensteuer: (spouse's withheld church tax)
- spouse_werbungskosten: (spouse's own work costs, EUR; empty = the Pauschbetrag)
- spouse_vorsorge: (total_deductible from calc vorsorge with the spouse's certificate)
- children: (number of children with Kindergeld or Kinderfreibetrag; 0 if none)
- kindergeld_months: (months per child, 0 to 12)
- child_share: (joint assessment: leave empty; a parent filing alone: 0.5 for one parent's share, 1 for both)
- single_parent: (yes if you live with your child and no other adult; no otherwise)
- single_parent_months: (empty = 12)
- wage_replacement: (Elterngeld, Kurzarbeitergeld, Arbeitslosengeld, Krankengeld of you and, if joint, your spouse; EUR, 0 if none)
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
- union_fees: (fees to a trade union only, EUR; other professional associations go into other_werbungskosten)
- spouse_union_fees: (from 2026; for earlier years add them to spouse_werbungskosten)
- second_home: (second household for work: months=12,rent=900,trips=40,km=300,meal_full_days=0,meal_partial_days=0,other=0,reimbursed=0[,abroad,full_rate=..,partial_rate=..])
- business_trip: (one line per trip or a yearly total: name=Trips,km=500,tickets=0,lodging=0,full_days=2,partial_days=4,breakfasts=2,mains=0,other=0,reimbursed=0[,own_car=no][,abroad,full_rate=..,partial_rate=..])
- item: (one line per work-equipment item: name=...,gross=...,date=YYYY-MM-DD or DD.MM.YYYY,share=0..1[,digital][,life=N])

## Sonderausgaben and capital income
- sonderausgaben: (donations and similar, EUR; withheld church tax is added automatically, Vorsorge comes from documents.md)
- kap_interest: (interest or dividends at a German bank, EUR)
- kap_withheld: (tax + Soli + church tax withheld by the bank, from its Steuerbescheinigung; empty = estimated)
- kap_allowance_used: (Sparer-Pauschbetrag used via a Freistellungsauftrag, EUR)

## Household services and support for relatives
- household_services: (labour cost of cleaning, caretaker, garden or winter service paid by bank transfer, also from the Nebenkostenabrechnung, EUR)
- household_minijob: (yearly cost of household help employed in a minijob, EUR)
- craftsman_labour: (labour cost of craftsmen at home paid by bank transfer, EUR)
- support: (one line per person: name=Mother,country=India,paid=2400,own_income=0,other_supporters=0,kv_pv=0,months=12)

## Family and health (one line per child or person)
- childcare: (child under 14, invoice and bank transfer, without meals or lessons: name=Child 1,costs=3000)
- school_fees: (recognised private school, without boarding, care or meals: name=Child 1,costs=2400)
- child_away: (child over 18 in training or study who lives away from home and for whom you get Kindergeld: name=Child 1,months=12)
- medical_costs: (total you paid yourself after refunds, also funeral or care costs that qualify, EUR)
- disability: (name=Me,degree=50 or name=Me,helpless; optional travel=general or severe, share=0.5 for one parent of a child)
- care: (a person you look after yourself without pay: name=Mother,grade=3,caregivers=1)

## Pension, alimony and training
- pension: (state pension, one line each: name=Pension,amount=12000,start=2020,allowance=2400,kv_pv=1300,owner=me or spouse; allowance = tax-free amount from the last Steuerbescheid, needed unless it started this or last year)
- alimony: (to a divorced or separated spouse who signs Anlage U: paid=6000,insurance=0)
- alimony_received: (alimony you received and agreed to tax, EUR)
- training: (first vocational training or first degree, one line per person: name=Me,costs=3000)
