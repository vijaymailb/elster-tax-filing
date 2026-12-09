---
name: start-tax-year
description: Start a German tax return for a given year. Creates private/my-tax-data.md, screens scope, shows deadline status. Use when the user says "start my tax return", "begin Steuererklärung" or names a tax year.
---
1. Show the disclaimer from CLAUDE.md.
2. Ask which tax year. Check deadline status in `knowledge/key-figures.md` (regular deadline, extended deadline with advisor, voluntary-filing window, late-filing penalty).
3. Delegate to the `tax-intake` subagent.
4. Summarise: scope result, missing info, next step (`check-documents`).
