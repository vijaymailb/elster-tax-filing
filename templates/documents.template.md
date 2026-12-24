# Values from my documents (copy to private/documents.md, never commit)

One value per line, numbers only (EUR). Read them from the Lohnsteuerbescheinigung by the printed LABEL, not the
line number. Leave a line out if the document does not show it. No Steuer-ID, Steuernummer, IBAN or address here.
tax_year is the year the certificate is for; the tools refuse values from another year.
kv_total / pv_total: the "Arbeitnehmerbeitraege zur Kranken- / Pflegeversicherung" line. Voluntarily insured (the
employer-subsidy line kv_employer is filled): that line is already the total. Compulsorily insured: it is your own
share; leave kv_employer and pv_employer empty.
Several employers: fill in one certificate, then add another `- employer: name` line and the second set of values
below it. The amounts are added up; put the main job (not Steuerklasse 6) first.
bundesland: the state you lived in (code such as BY or the name); it decides public holidays.

- tax_year:
- employer:
- steuerklasse:
- kinderfreibetraege:
- bundesland:
- gross:
- lohnsteuer:
- soli:
- kirchensteuer:
- rv_employee:
- rv_employer:
- kv_total:
- kv_employer:
- pv_total:
- pv_employer:
- alv:
- commute_benefit:
