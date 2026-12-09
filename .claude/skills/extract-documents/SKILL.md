---
name: extract-documents
description: Read payslips, invoices and receipts from private/inbox into structured JSON via the Claude API, then summarise. Use when the user has scanned documents to process.
---
1. Tell the user: files in `private/inbox/` will be sent to the Anthropic API; Steuer-ID and IBAN are redacted before saving.
2. Ask for explicit confirmation, then have the user run `python -m taxhelper extract` (they confirm the prompt themselves) followed by `python -m taxhelper aggregate --year YEAR`.
3. Read `private/extracted-summary.md`. List every item under "Needs manual review" and ask the user to check the originals.
