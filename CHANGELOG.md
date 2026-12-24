# Changelog

## 0.4.1
Fixed
- Redaction of extracted documents missed an IBAN that was followed by more text. IBANs are now found by their country length, in any case and with or without spaces. If you used `extract` before, check the files in `private/extracted/`.
- `summary` marks missing household facts (`joint`, `children`, `kindergeld_months`, `church_rate`) as ASSUMED instead of using a default silently.
- Couples with two incomes: the Arbeitnehmer-Pauschbetrag applies to each person separately, and the ELSTER sheet has a second Anlage N.
- Equipment dates may be written DD.MM.YYYY; unreadable dates and a negative useful life are errors, and a missing date is an open item.
- Negative, unreadable or misspelt lines in `private/inputs.md` are errors.
- `new-year` also archives `private/inputs.md` and starts a new one.
- `read-pdf` lists every item of an invoice with its own amount.
- Personal-data scan (pre-commit hook and CI): also blocks images, Word files, e-mails and archives, a Steuer-ID written with spaces and a lower-case IBAN.
- Agent guard: blocks copying, moving, packing or redirecting `private/` content to another folder, forced `git add`, `git stash --all` and skipping the pre-commit hook.

Added
- `summary` and `elster-sheet` include household services, craftsmen, support for relatives and a spouse's wages.
- `crosscheck` and `summary` compare `private/inputs.md` with the intake answers.
- `docs/USER_GUIDE.md` and this changelog.

## 0.4.0
- `summary`, `elster-sheet`, `read-pdf`, `pii-scan`, `figures-check`; git pre-commit hook; whole-section intake answers; yearly figures reminder.

## 0.3.0
- Year check for `private/documents.md`, Jobticket in the commute calculation, home-office days, `calc equipment`, `new-year --carry`, more crosschecks, rules for tax filing costs.

## 0.2.0
- Agent permissions and instructions aligned, weekend and holiday shift for deadlines, stricter agent guard.
