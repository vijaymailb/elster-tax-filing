Local-only folder (git-ignored). Your files live here: `my-tax-data.md` (intake answers), `documents.md`
(certificate values), `inputs.md` (facts for the estimate), PDFs and scans, and the generated `YEAR-summary.md`,
`YEAR-elster-sheet.md` and `local-extracted.md`. Nothing in this folder except this README is ever committed;
the pre-commit hook (`git config core.hooksPath .githooks`) and CI block it.
