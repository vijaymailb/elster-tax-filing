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

Health and care insurance lines: on the electronic certificate the employee line for statutory health or care insurance usually holds
the TOTAL contribution including the employer share (check: it is about twice the employer subsidy line). `calc vorsorge`
therefore asks for the total and the employer subsidy separately. If your line is only about as large as the subsidy, it holds
the employee share only; tell the tool so by entering the total (employee plus subsidy). Status: unverified reading, check with ELSTER.

Put the values once into `private/documents.md` (template: `templates/documents.template.md`). `crosscheck` and `calc vorsorge --docs-file`
read it.
