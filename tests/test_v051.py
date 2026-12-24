"""aggregate: documents that are skipped or undated are always reported. Fictional data."""
import json
import tempfile
import unittest
from pathlib import Path

from taxhelper.aggregate import aggregate, to_markdown


def run(*records, year=2026):
    d = Path(tempfile.mkdtemp())
    for i, r in enumerate(records):
        (d / f"{i}.json").write_text(r if isinstance(r, str) else json.dumps(r))
    s = aggregate(d, year)
    return s, to_markdown(s)


def rec(kind, tax_year=None, **fields):
    return {"doc_type": kind, "source_file": f"{kind}.pdf", "tax_year": tax_year, "warnings": [], "fields": fields}


class AggregateReportTests(unittest.TestCase):
    def test_other_year_is_reported_not_counted(self):
        s, md = run(rec("lohnsteuerbescheinigung", 2025, brutto_arbeitslohn=1000), rec("lohnsteuerbescheinigung", 2026, brutto_arbeitslohn=500))
        self.assertEqual(s["employment"]["brutto"], 500)
        self.assertEqual(len(s["needs_review"]), 1)
        self.assertIn("tax year 2025, not 2026", md)

    def test_undated_documents_are_flagged(self):
        s, md = run(rec("donation_receipt", amount=50, date=None), rec("insurance_statement", annual_contribution=100))
        self.assertEqual((s["donations"], s["insurance"], len(s["needs_review"])), (50, 100, 2))
        self.assertIn("No date or tax year found", md)

    def test_dated_or_labelled_documents_are_not_flagged(self):
        s, _ = run(rec("donation_receipt", amount=50, date="2026-03-01"), rec("donation_receipt", 2026, amount=20, date=None))
        self.assertEqual((s["donations"], s["needs_review"]), (70, []))

    def test_damaged_files_are_skipped_and_named(self):
        s, md = run('{"doc', "[1, 2]", rec("donation_receipt", 2026, amount=5, date="2026-01-02"))
        self.assertEqual(s["donations"], 5)
        self.assertEqual([n["file"] for n in s["needs_review"]], ["0.json", "1.json"])
        self.assertIn("damaged", md)

    def test_without_a_year_nothing_is_filtered(self):
        s, _ = run(rec("lohnsteuerbescheinigung", 2025, brutto_arbeitslohn=1000), year=None)
        self.assertEqual((s["employment"]["brutto"], s["needs_review"]), (1000, []))


if __name__ == "__main__":
    unittest.main()
