---
name: run-pipeline
description: Explain and guide the one-command pipeline (extract, aggregate, agent review, report). Use when the user wants everything automated.
---
The user runs `python -m taxhelper run --year YEAR` in their terminal (needs `ANTHROPIC_API_KEY`). It extracts documents (after a confirmation prompt), writes `private/extracted-summary.md`, runs the deduction-finder and return-reviewer subagents, and writes `private/report.md`. Afterwards read `private/report.md` with the user and go through open items. If the user prefers that nothing is uploaded, use the local flow instead: `read-pdf`, `crosscheck`, `summary`, `elster-sheet` (see README).
