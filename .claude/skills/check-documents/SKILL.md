---
name: check-documents
description: Check which documents the user has versus what is needed for the return. Use after intake or when the user asks "what documents do I need".
---
1. Read `knowledge/documents-checklist.md` and `private/my-tax-data.md`.
2. Produce a table: document, needed because, status (have / missing / not applicable).
3. For missing items, say where to get them (employer, insurer, ELSTER Belegabruf, bank).
4. If the user has text PDFs in `private/`, `python -m taxhelper read-pdf --year YEAR` lists what each one is (certificate, invoice) without uploading anything.
5. Note that ELSTER pre-fills many values via Belegabruf for users with certificate access; the user must still verify them.
