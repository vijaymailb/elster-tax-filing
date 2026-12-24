# Security and privacy

This tool handles tax data, so privacy problems matter more than usual.

## Report a problem
Open a private security advisory on GitHub (Security tab, "Report a vulnerability") for anything that could leak personal data, for example a guardrail that fails to block a Steuer-ID or IBAN, or a path that writes personal data outside `private/`. Do not post real personal data in a public issue.

## What the project does to protect users
- Personal data lives only in `private/`, which is git-ignored.
- `.claude/hooks/guard.py` blocks writing a Steuer-ID or IBAN outside `private/`, blocks staging files from `private/`, blocks sending `private/` data over the network, and blocks copying or redirecting it to another folder.
- `python -m taxhelper doctor` shows whether the guardrails are switched on.
- Git hooks for files and commit messages (`.githooks/`, enable with `git config core.hooksPath .githooks`) and a CI step run `python -m taxhelper pii-scan`: files under `private/`, PDFs, spreadsheets, Word files, images, e-mails, archives and any valid Steuer-ID or IBAN are blocked. Names, addresses and amounts are not recognised.
- `read-pdf` reads text PDFs locally; only `extract` uploads files, after confirmation.
- Extraction output is redacted before it is saved. The original file you upload is sent to Anthropic in full, so black out personal identifiers first.
- The tool never logs in to ELSTER and never submits anything.

## Limits
The guardrails are pattern-based and depend on the host app enforcing them. They do not replace your own care.
