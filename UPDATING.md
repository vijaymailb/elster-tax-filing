# Yearly update checklist

Do this each January (or ask Claude: "update figures for 2027" to use the `update-figures` skill).

1. Check official sources: ELSTER, Bundesfinanzministerium, EStG at gesetze-im-internet.de.
2. Add a new year block to `data/key_figures.json`. Do not overwrite earlier years. Every year block must have the same keys, including the income tax tariff (`tarif_*`, from the consolidated § 32a EStG of that year, e.g. https://www.buzer.de/32a_EStG.htm), the Grundfreibetrag and maintenance cap, and the Ländergruppe factors. Update `COUNTRY_GROUPS_BY_YEAR` in `taxhelper/calc.py` from the BMF Ländergruppeneinteilung of that year, and the deadlines table in `knowledge/key-figures.md`.
3. Status values: `verified` (statute/official), `reported` (consumer guides), `unverified` (not checked).
4. Mirror the changes in `knowledge/key-figures.md`.
5. Check form changes in `knowledge/elster-forms.md`.
6. Run `python -m unittest discover -s tests -t .` and add test cases for any rule that changed shape.
7. Open a PR with source links in the description.

## Every January
Add the new tax year to `data/key_figures.json` and `knowledge/key-figures.md`: Grundfreibetrag and tariff coefficients (§ 32a EStG), Soli Freigrenze (§ 3 SolzG), Pauschbeträge, commute rates, the BMF Ländergruppen list (`taxhelper/laender.py`) and the filing deadlines. Mark a figure `verified` only after reading it in the statute or a BMF letter, then run the tests.

## Also each January
- Add the new year to `data/deadlines.json` (regular, adviser, voluntary), with a source. Store the statutory date; `taxhelper/deadlines.py` applies the weekend and holiday shift itself.
- Re-read § 10, § 20 Abs. 9, § 32d, § 9 and § 4 Abs. 5 Nr. 6c EStG and update the figures used by `calc vorsorge`, `calc kap` and the home-office flat rate.
