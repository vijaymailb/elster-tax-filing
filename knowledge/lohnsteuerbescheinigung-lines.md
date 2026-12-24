# Lohnsteuerbescheinigung (electronic wage tax certificate): what the lines mean

Status: unverified for every year. Line numbers move between years, so always match the printed LABEL on your
form, not the number. Check the line numbers against the official sample (Muster) for your tax year, published by
the Finanzverwaltung and the BMF.

| Label on the form (typical) | Typical line | Goes to / used for |
|---|---|---|
| Dauer des Dienstverhältnisses, Anzahl "U" | 1 to 2 | Periods without wage entitlement (U = at least 5 consecutive working days). Other letter codes next to these lines: ask the employer or a Lohnsteuerhilfeverein, do not guess |
| Bruttoarbeitslohn einschließlich Sachbezüge | 3 | Anlage N, gross wage |
| Einbehaltene Lohnsteuer | 4 | Anlage N, tax withheld |
| Einbehaltener Solidaritätszuschlag | 5 | Anlage N |
| Einbehaltene Kirchensteuer des Arbeitnehmers / des Ehegatten | 6, 7 | Anlage N |
| Versorgungsbezüge, ermäßigt besteuerter Arbeitslohn, Entschädigungen | 8 to 20 | Special cases: ask a professional |
| Steuerfreie Arbeitgeberleistungen (for example Jobticket, Fahrtkostenzuschüsse) | 17 to 20 | Reduce the commute deduction if the employer paid commute costs |
| Arbeitgeber- und Arbeitnehmeranteil Rentenversicherung | about 22 to 23 | Vorsorgeaufwand |
| Arbeitnehmerbeiträge Kranken-, Pflege-, Arbeitslosenversicherung | about 24 to 28 | Vorsorgeaufwand; statutory vs private insurance is shown by which lines are filled and by the employer subsidy lines. Never infer it, read the lines |

Rules for the agent
- Ask the user to type the figure together with the label printed next to it, and record both.
- If a letter code or label is not on this list, say it is unknown and list it as an open item for the employer or adviser.
- Typed answers that contradict the printed figures are resolved in favour of the document. Run `python -m taxhelper crosscheck` with the `--doc-*` options.

Health and care insurance lines: read the "Arbeitnehmerbeiträge zur gesetzlichen Kranken- / sozialen Pflegeversicherung"
line into `kv_total` / `pv_total`. If you are voluntarily insured, the certificate also shows tax-free employer subsidies
("Steuerfreie Arbeitgeberzuschüsse") and the employee line already holds the total contribution: enter the subsidies as
`kv_employer` / `pv_employer`. If you are compulsorily insured, there is no subsidy line and the employee line is your own
share: leave `kv_employer` / `pv_employer` empty. `calc vorsorge` gives the right result in both cases. Never infer the
insurance type; read which lines are filled. Status: unverified reading, ELSTER decides.

Put the values once into `private/documents.md` (template: `templates/documents.template.md`), starting with `tax_year` (several employers: one `- employer: name` line per certificate, main job first), or let
`python -m taxhelper read-pdf --year Y --write-documents` fill the empty lines from the certificate printout (matched by label,
never overwriting). `crosscheck`, `calc vorsorge --docs-file`, `calc commute --docs-file` and `summary` read it.
