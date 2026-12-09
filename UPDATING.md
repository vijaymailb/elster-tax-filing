# Yearly update checklist

Do this each January (or ask Claude: "update figures for 2027" to use the `update-figures` skill).

1. Check official sources: ELSTER, Bundesfinanzministerium, EStG at gesetze-im-internet.de.
2. Add a new year block to `data/key_figures.json`. Do not overwrite earlier years.
3. Status values: `verified` (statute/official), `reported` (consumer guides), `unverified` (not checked).
4. Mirror the changes in `knowledge/key-figures.md`.
5. Check form changes in `knowledge/elster-forms.md`.
6. Run `python -m unittest discover -s tests -t .` and add test cases for any rule that changed shape.
7. Open a PR with source links in the description.
