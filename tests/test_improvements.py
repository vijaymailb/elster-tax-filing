"""Tests for the year-safe documents file, commute benefit, equipment, home-office days and new crosschecks."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from taxhelper import calc, cli, consistency, docs, intake, workdays
from taxhelper.aggregate import aggregate

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "examples" / "sample-my-tax-data.md"


def run_cli(argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
        rc = cli.main(argv)
    return rc, buf.getvalue()


class DocumentsYearTests(unittest.TestCase):
    def test_parse_year_and_text_keys(self):
        d = docs.parse("- tax_year: 2026\n- bundesland: BY\n- gross: 1.000,50\n- kinderfreibetraege: 1,0\n")
        self.assertEqual(d, {"tax_year": 2026, "bundesland": "BY", "gross": 1000.5, "kinderfreibetraege": 1.0})

    def test_load_refuses_other_year(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "documents.md"
            p.write_text("- tax_year: 2025\n- gross: 100\n")
            with self.assertRaises(ValueError):
                docs.load(p, year=2026)
            self.assertEqual(docs.load(p, year=2025)["gross"], 100)

    def test_missing_year_warns(self):
        self.assertTrue(docs.year_warnings({"gross": 1}, 2026))
        self.assertFalse(docs.year_warnings({"tax_year": 2026}, 2026))

    def test_vorsorge_cli_refuses_wrong_year(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "documents.md"
            p.write_text("- tax_year: 2025\n- rv_employee: 100\n")
            rc, _ = run_cli(["calc", "vorsorge", "--year", "2026", "--docs-file", str(p)])
            self.assertEqual(rc, 2)


class NewYearTests(unittest.TestCase):
    def _setup(self, d):
        text = SAMPLE.read_text(encoding="utf-8")
        (d / "my-tax-data.md").write_text(text)
        (d / "documents.md").write_text("- tax_year: 2025\n- gross: 50000\n")

    def test_archives_documents_and_starts_new_one(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            self._setup(d)
            intake.new_year(2026, d)
            self.assertTrue((d / "documents.2025.md").is_file())
            self.assertEqual(docs.parse((d / "documents.md").read_text())["tax_year"], 2026)
            self.assertNotIn("gross", docs.parse((d / "documents.md").read_text()))

    def test_carry_marks_answers_for_confirmation(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            self._setup(d)
            intake.new_year(2026, d, carry=True)
            new = (d / "my-tax-data.md").read_text()
            self.assertIn("confirm)", new)
            r = intake.check(d / "my-tax-data.md")
            self.assertTrue(r["to_confirm"])
            labels = [l.lower() for _, l in r["to_confirm"]]
            self.assertTrue(all(any(l.startswith(c) for c in intake.CARRY_LABELS) for l in labels))
            self.assertFalse(any("bruttoarbeitslohn" in l for l in labels))  # amounts are never carried
            rc, _ = run_cli(["intake-check", "--file", str(d / "my-tax-data.md")])
            self.assertEqual(rc, 1)

    def test_without_carry_nothing_is_copied(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            self._setup(d)
            intake.new_year(2026, d)
            self.assertNotIn("confirm)", (d / "my-tax-data.md").read_text())


class CommuteAndDaysTests(unittest.TestCase):
    def test_employer_benefit_reduces_commute(self):
        r = calc.commute(2026, 40, 48, uses_car=False, employer_benefit=300)
        self.assertEqual(r["flat_rate_before_benefit"], 729.6)
        self.assertEqual(r["amount"], 429.6)

    def test_benefit_above_flat_rate(self):
        r = calc.commute(2026, 5, 10, employer_benefit=500)
        self.assertEqual(r["amount"], 0)
        self.assertTrue(any("benefit" in w for w in r["warnings"]))

    def test_cli_reads_benefit_from_docs_file(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "documents.md"
            p.write_text("- tax_year: 2026\n- commute_benefit: 300\n")
            rc, out = run_cli(["calc", "commute", "--year", "2026", "--km", "40", "--days", "48", "--docs-file", str(p)])
            self.assertEqual(rc, 0)
            self.assertEqual(json.loads(out)["amount"], 429.6)

    def test_office_days_give_home_office_days(self):
        r = workdays.commute_days(2026, "BY", vacation_days=30, sick_days=5, office_days=50)
        self.assertEqual(r["home_office_days_estimate"], r["working_days_after_holidays"] - 30 - 5 - 50)
        with self.assertRaises(ValueError):
            workdays.commute_days(2026, "BY", home_office_days=5, office_days=5)

    def test_cli_office_adds_flat_rate(self):
        rc, out = run_cli(["calc", "commute-days", "--year", "2026", "--state", "BY", "--vacation", "30", "--sick", "5",
                           "--office", "50"])
        d = json.loads(out)
        self.assertEqual(d["homeoffice_flat_rate"], d["homeoffice_days_counted"] * 6)


class EquipmentTests(unittest.TestCase):
    def test_gwg_full_deduction(self):
        r = calc.equipment(2026, [{"name": "SSD", "gross": 150.0, "date": "2026-04-01", "share": 1}])
        self.assertEqual(r["borderline_total"], 150.0)

    def test_share_is_required(self):
        with self.assertRaises(ValueError):
            calc.equipment(2026, [{"name": "SSD", "gross": 100, "date": "2026-01-01"}])

    def test_mostly_private_and_other_year(self):
        r = calc.equipment(2026, [{"name": "heater", "gross": 90.0, "date": "2026-10-01", "share": 0.05},
                                  {"name": "old", "gross": 100, "date": "2025-05-01", "share": 1},
                                  {"name": "future", "gross": 100, "date": "2027-01-01", "share": 1}])
        self.assertEqual(r["borderline_total"], 0)

    def test_mixed_share(self):
        r = calc.equipment(2026, [{"name": "chair", "gross": 300, "date": "2026-02-01", "share": 0.5}])
        self.assertEqual(r["borderline_total"], 150)
        self.assertIn("note", r["items"][0])

    def test_above_gwg_needs_life_or_digital(self):
        item = {"name": "desk", "gross": 1309, "date": "2026-07-10", "share": 1}
        with self.assertRaises(ValueError):
            calc.equipment(2026, [item])
        r = calc.equipment(2026, [dict(item, life_years=13)])
        self.assertAlmostEqual(r["borderline_total"], round(1309 / 13 * 6 / 12, 2), places=2)
        r = calc.equipment(2026, [dict(item, digital=True)])
        self.assertEqual(r["borderline_total"], 1309)

    def test_afa_second_year(self):
        r = calc.equipment(2026, [{"name": "desk", "gross": 1300, "date": "2025-07-10", "share": 1, "life_years": 13}])
        self.assertEqual(r["borderline_total"], 100)

    def test_cli_item_parsing(self):
        rc, out = run_cli(["calc", "equipment", "--year", "2026",
                           "--item", "name=SSD,gross=150,date=2026-04-01,share=1",
                           "--item", "name=Laptop,gross=1500,date=2026-05-01,share=0.8,digital"])
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(out)["borderline_total"], round(150 + 1200, 2))


class EstimateWarningTests(unittest.TestCase):
    def test_small_additional_payment_is_explained(self):
        # generic figures, not anyone's real data: zvE lands just above what was withheld
        r = calc.estimate(2026, 100000, joint=True, certain_werbungskosten=1300, vorsorge_deductible=16000,
                          children=2, withheld_lohnsteuer=15200)
        self.assertLess(r["refund_range"][0], 0)
        self.assertTrue(any("Pauschbetrag" in w and "payroll" in w for w in r["warnings"]))


class CrosscheckTests(unittest.TestCase):
    BASE = ("## A. Scope check\n- Tax year or years to file: 2026\n## B. Personal basics\n"
            "- Own or rent your home, and Bundesland of residence: rent, Hessen\n"
            "## C. Marital status\n- Marital status: married\n- Your Steuerklasse: 3\n"
            "## J. Children\n- Number of children: 2\n- Kindergeld received: yes, 12 months, 518 EUR per month\n")

    def levels(self, text, d):
        return consistency.check(text, d)

    def test_documents_from_other_year_conflict(self):
        f = self.levels(self.BASE, {"tax_year": 2025, "gross": 1})
        self.assertTrue(any(l == "CONFLICT" and "tax year 2025" in m for l, m in f))
        f = self.levels(self.BASE, {"gross": 1})
        self.assertTrue(any(l == "CHECK" and "no tax_year" in m for l, m in f))

    def test_kinderfreibetraege(self):
        f = self.levels(self.BASE, {"tax_year": 2026, "kinderfreibetraege": 1.0})
        self.assertTrue(any("Kinderfreibetraege" in m for _, m in f))
        f = self.levels(self.BASE, {"tax_year": 2026, "kinderfreibetraege": 2.0})
        self.assertFalse(any("Kinderfreibetraege" in m for _, m in f))

    def test_kindergeld_amount(self):
        self.assertFalse(any("Kindergeld typed" in m for _, m in self.levels(self.BASE, {})))
        wrong = self.BASE.replace("518 EUR", "500 EUR")
        self.assertTrue(any("Kindergeld typed" in m for _, m in self.levels(wrong, {})))

    def test_bundesland(self):
        self.assertTrue(any("Bundesland" in m for _, m in self.levels(self.BASE, {"bundesland": "BY"})))
        self.assertFalse(any("Bundesland" in m for _, m in self.levels(self.BASE, {"bundesland": "Hessen"})))
        english = self.BASE.replace("rent, Hessen", "rent, owned by a landlord")
        self.assertFalse(any("Bundesland" in m for _, m in self.levels(english, {"bundesland": "HE"})))


class ExtractionReviewTests(unittest.TestCase):
    def test_work_equipment_needs_confirmation(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "a.json").write_text(json.dumps({"doc_type": "invoice", "source_file": "a.pdf", "warnings": [],
                                                        "fields": {"category": "work_equipment", "total_gross": 40.0,
                                                                   "description": "laundry basket"}}))
            s = aggregate(d)
            self.assertTrue(any("laundry basket" in w for n in s["needs_review"] for w in n["warnings"]))


if __name__ == "__main__":
    unittest.main()
