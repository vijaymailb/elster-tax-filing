# Yearly update checklist

Do this each January (or ask Claude: "update figures for 2027" to use the `update-figures` skill). A scheduled
GitHub workflow (`.github/workflows/figures-reminder.yml`) runs `python -m taxhelper figures-check` on 10 January and
1 March and fails, so GitHub emails the owner, while this or last year's figures or deadlines are missing.

1. Check official sources first: ELSTER, Bundesfinanzministerium, EStG at gesetze-im-internet.de. Consumer guides only to cross-check.
2. Add a new year block to `data/key_figures.json`. Do not overwrite earlier years. Every year block must have the same keys, including the income tax tariff (`tarif_*`, from the consolidated § 32a EStG of that year, e.g. https://www.buzer.de/32a_EStG.htm), the Grundfreibetrag and maintenance cap, Soli Freigrenze (§ 3 SolzG), Pauschbeträge, commute rates, Kindergeld and Kinderfreibetrag, the Vorsorge caps, the filing-costs simplification and the Ländergruppe factors.
3. Status values: `verified` (statute or official publication read directly), `reported` (consumer guides), `unverified` (not checked). Add every source to `_sources`.
   Add a `pension_share_YEAR` key for the new start year to every year block (§ 22 Nr. 1 EStG).
4. Mirror the changes in `knowledge/key-figures.md` (one column per year).
5. Add the new year to `data/deadlines.json` (regular, adviser, voluntary), with a source. Store the statutory date; `taxhelper/deadlines.py` applies the weekend and holiday shift itself.
6. Update the BMF Ländergruppen list in `taxhelper/laender.py` (`SUPPORTED_YEARS`, `VERIFIED_YEARS` and the country data).
7. Re-read § 10, § 20 Abs. 9, § 32d, § 9 and § 4 Abs. 5 Nr. 6c EStG and update the figures used by `calc vorsorge`, `calc kap` and the home-office flat rate.
8. Check form and label changes: `knowledge/elster-forms.md`, `knowledge/lohnsteuerbescheinigung-lines.md`, the ELSTER labels in `taxhelper/elster_sheet.py` and the certificate labels that `read-pdf` matches in `taxhelper/local_extract.py` (`CERT_RULES`).
9. Run `python -m unittest discover -s tests -t .` and `python -m taxhelper figures-check`; add test cases for any rule that changed shape.
10. Open a pull request with source links in the description.
