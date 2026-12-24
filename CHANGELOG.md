# Changelog

## 0.5.1
Fixed (only the optional Claude API flow: `extract`, `aggregate`, `run`)
- Documents for another tax year were left out without a word; they are now listed under "Needs manual review".
- Documents without a date or tax year are still counted, but flagged for you to check.
- A damaged results file stopped `aggregate`; it is now skipped and named.

## 0.5.0
Fixed
- A missing certificate line (Lohnsteuer, pension, health or care insurance) is marked ASSUMED instead of silently counting as 0.
- Several employers: amounts of all certificates are added up; before, the last one silently replaced the others.
- Parents filing alone: one parent's half of the child allowance and Kindergeld (`child_share`) instead of both halves.
- Soli and church tax are always based on the tax after the Kinderfreibetrag, even when Kindergeld is better.
- Office, home-office, vacation and sick days that cannot fit into the year are reported.
- **Duty to file:** Steuerklasse 3 alone was treated as a reason to file. It is one only when both spouses had wages (§ 46 Abs. 2 Nr. 3a EStG). `summary` now names the reasons it finds.
- Support for relatives: the limits shrink for months without support (`months`), Germany is accepted as a country, and the limit based on your own income is mentioned.
- Numbers written with a space (`1 200`) were read as 1. Misspelt lines in `private/documents.md` were ignored; now they are errors.
- `new-year` run twice for the same year started a blank file; it now stops unless you add `--force`, and never overwrites an archive.
- `read-pdf` skips a damaged or password-protected PDF instead of stopping. Files saved with a byte-order mark (Windows) are read correctly.
- An Anlage KAP result that would cost money is reported but not counted.
- An answer recorded with `intake-set` can no longer spill into other questions.
- Agent guard: blocks `cp -t` out of `private/`.

Added
- `wage_replacement`: Elterngeld, Kurzarbeitergeld and similar raise the tax rate (Progressionsvorbehalt).
- `calc family`: single-parent relief, childcare costs and school fees.
- `calc medical`: medical and similar costs above your own burden.
- `calc disability`: disability and care allowances, travel flat rate.
- `calc second-home`: second household for work, in Germany and abroad.
- `calc business-trip`, `calc alimony`, `calc training` (first training or degree) and `calc pension` (statutory pension).
- Union fees count on top of the Pauschbetrag from 2026.
- All of them are part of `summary`, `elster-sheet` and `crosscheck` (new lines in `templates/inputs.template.md`).
- `doctor` checks the setup; a second git hook checks commit messages.
- Household help in a minijob and adult children in training away from home.
- German user guide: `docs/BENUTZERHANDBUCH.md`.

Changed
- Withheld church tax is added to the Sonderausgaben automatically. If your `private/inputs.md` already includes it in `sonderausgaben`, remove it there.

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
