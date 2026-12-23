---
name: extract-documents
description: Read the Lohnsteuerbescheinigung, invoices and receipts. Text PDFs are read locally first (nothing uploaded); scans go to the Claude API only after confirmation. Use when the user has documents to process.
---
1. Text PDFs first, locally: ask the user to run (or run) `python -m taxhelper read-pdf --year YEAR` (add `--write-documents` to fill empty lines of `private/documents.md`; it never overwrites and reports conflicts). Read `private/local-extracted.md`. Household items are never work equipment; for possible work equipment ask the work share and add an `- item:` line to `private/inputs.md`.
2. Only for scans or photos without a text layer: tell the user that files in `private/inbox/` will be sent to the Anthropic API (Steuer-ID and IBAN are redacted before saving, the upload itself is the full file). Ask for explicit confirmation, then have the user run `python -m taxhelper extract` followed by `python -m taxhelper aggregate --year YEAR`.
3. Read `private/extracted-summary.md`. List every item under "Needs manual review" and ask the user to check the originals.
