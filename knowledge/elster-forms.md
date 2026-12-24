# ELSTER form map (employee)

Layouts change every year. Use ELSTER's on-screen help if a name differs.

| Form | What goes in | Source document |
|---|---|---|
| Hauptvordruck (ESt 1 A) | Personal data of both spouses for joint filing, bank details, choice of Zusammenveranlagung | Own records |
| Anlage N | Wages, tax withheld, Werbungskosten: office days and km (ELSTER subtracts a tax-free Jobticket itself), home-office days, equipment, training, tax filing costs. One per spouse with wage income | Lohnsteuerbescheinigung, receipts |
| Anlage Vorsorgeaufwand | Insurance and pension contributions | Insurer statements, Belegabruf |
| Anlage Sonderausgaben | Church tax, donations, other special expenses | Receipts |
| Anlage Unterhalt | Maintenance for needy relatives, also abroad: one block per person (relationship, months, amounts paid, their own income and assets, country of residence) | Transfer records, recipient's declaration, proof of their income and assets |
| Anlage Kind | Child data, care costs | Birth certificates, invoices |
| Anlage Haushaltsnahe Aufwendungen | Household services, craftsman labour | Invoices + bank transfers |
| Anlage Außergewöhnliche Belastungen | Medical costs, disability and care allowances (a child's disability allowance: Anlage Kind) | Receipts, refund letters, official notice |
| Anlage R | Statutory pension, one per person | Rentenbezugsmitteilung (usually pre-filled) |
| Anlage U / Anlage SO | Alimony paid (recipient signs Anlage U) / alimony received | Transfer records |
| Anlage KAP | Capital income at a German bank: request to review the tax withheld, interest, tax and Soli withheld, Sparer-Pauschbetrag used | Bank's Steuerbescheinigung |

`python -m taxhelper elster-sheet --year Y` writes `private/Y-elster-sheet.md`, a checklist of what to type where, from your own files.

Tips
- Register for an ELSTER certificate early; activation by post can take about a week.
- Use "Belegabruf" to pre-fill data, then verify every pre-filled number.
- Use ELSTER's "Prüfen" function before sending.
- Keep the PDF of the submitted return and the transmission receipt.
