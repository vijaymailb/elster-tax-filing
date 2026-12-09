---
name: find-deductions
description: Identify applicable deductions (Werbungskosten, Sonderausgaben, haushaltsnahe Aufwendungen, Kinder) with conditions and proof. Use after documents are checked or when the user asks what they can deduct.
---
Delegate to the `deduction-finder` subagent. Present its result grouped by ELSTER Anlage. Ask the user for amounts they have not yet given. Save a short summary to `private/deductions-summary.md`.
