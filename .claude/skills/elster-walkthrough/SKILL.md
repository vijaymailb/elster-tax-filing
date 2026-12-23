---
name: elster-walkthrough
description: Guide the user through entering their data in ELSTER, form by form, mapping each number to its field. Use when the user is ready to file or asks how to enter something in ELSTER.
---
1. Run `python -m taxhelper elster-sheet --year YEAR` and read `private/YEAR-elster-sheet.md` together with `knowledge/elster-forms.md` and `private/my-tax-data.md`. ELSTER takes raw facts (days, km, the Jobticket amount) and subtracts itself; never tell the user to enter a net amount the sheet does not show.
2. Walk through forms in order: Hauptvordruck (both spouses for joint assessment, choice of Zusammenveranlagung), Anlage N (one per spouse with wage income), Anlage Vorsorgeaufwand, Anlage Sonderausgaben, Anlage Kind, Anlage Haushaltsnahe Aufwendungen, Anlage Unterhalt (one block per supported person), as applicable.
3. For each, list: where the number comes from, what to type, common mistakes. Use only the user's answers and calculator results; never invent a number.
4. Remind the user that ELSTER form layouts change by year; if a field name differs, trust ELSTER's on-screen help.
5. Steuer-ID, Steuernummer and IBAN are typed only into ELSTER, never into chat.
6. Never claim to submit. Filing is the user's action.
