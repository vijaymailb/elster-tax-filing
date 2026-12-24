"""Regression tests for v0.5.0 (general audience: parents, benefits, church tax, several employers). Fictional data."""
import unittest

from taxhelper import calc, consistency, docs, elster_sheet, summary
from tests.test_guard import run_hook
from tests.test_v041 import BASE, DOCS, run
from tests.helpers import run_docs


class CertificateTests(unittest.TestCase):
    def test_missing_lines_are_assumed(self):
        for key in ("lohnsteuer", "rv_employee", "kv_total", "pv_total"):
            text = "".join(l + "\n" for l in DOCS.splitlines() if not l.startswith(f"- {key}:"))
            self.assertTrue(any(key in a for a in run_docs(BASE, text)["assumed"]), key)
        self.assertEqual(run()["assumed"], [])

    def test_several_employers_are_added_up(self):
        d = docs.parse("- tax_year: 2026\n- employer: A\n- steuerklasse: 1\n- gross: 30000\n- lohnsteuer: 3000\n"
                       "- employer: B\n- steuerklasse: 6\n- gross: 10000.50\n- lohnsteuer: 2500\n")
        self.assertEqual((d["gross"], d["lohnsteuer"], d["steuerklasse"], d["certificates"]), (40000.5, 5500, 1, 2))

    def test_shared_lines_before_first_employer(self):
        with self.assertRaises(ValueError):
            docs.parse("- gross: 1\n- employer: A\n- gross: 2\n")

    def test_duplicates_and_mixed_years_are_errors(self):
        for text in ("- gross: 1\n- gross: 2", "- employer: A\n- tax_year: 2025\n- employer: B\n- tax_year: 2026"):
            with self.assertRaises(ValueError):
                docs.parse(text)

    def test_sheet_mentions_each_certificate(self):
        s = run_docs(BASE, "- employer: A\n" + DOCS + "- employer: B\n- gross: 5000\n- lohnsteuer: 500\n")
        self.assertEqual(s["documents"]["gross"], 65000)
        self.assertIn("each one separately", elster_sheet.build(s))


class ChildTests(unittest.TestCase):
    def test_soli_and_church_tax_always_use_the_child_allowance(self):
        with_child = calc.estimate(2026, 60000, joint=True, children=1, church_rate=0.09)["certain_only"]
        z = calc.zve(2026, 60000, joint=True, children=1)
        self.assertEqual(z["guenstigerpruefung"], "Kindergeld")
        base = calc.refund(2026, z["zve_with_kinderfreibetrag"], joint=True)["income_tax"]
        self.assertAlmostEqual(with_child["church_tax"], round(base * 0.09, 2), places=2)
        self.assertLess(base, with_child["income_tax"])

    def test_one_parent_gets_half(self):
        full, half = (calc.zve(2026, 90000, children=1, child_share=s) for s in (1, 0.5))
        self.assertEqual(half["kinderfreibetrag_total"] * 2, full["kinderfreibetrag_total"])
        self.assertEqual(half["kindergeld_received"] * 2, full["kindergeld_received"])
        s = run("- tax_year: 2026\n- joint: no\n- children: 1\n- kindergeld_months: 12\n- church_rate: 0\n")
        self.assertTrue(any("child_share" in a for a in s["assumed"]))
        self.assertTrue(any("single_parent" in o for o in s["open_items"]))


class ProgressionTests(unittest.TestCase):
    def test_rate_from_total_applies_to_zve(self):
        plain = calc.refund(2026, 40000)["income_tax"]
        total = calc.refund(2026, 50000)["income_tax"]
        r = calc.refund(2026, 40000, wage_replacement=10000)["income_tax"]
        self.assertGreater(r, plain)
        self.assertLessEqual(abs(r - 40000 * total / 50000), 1)

    def test_replacement_itself_is_not_taxed(self):
        self.assertEqual(calc.refund(2026, 0, wage_replacement=20000)["income_tax"], 0)

    def test_summary_and_intake_check(self):
        a, b = run(), run(BASE + "- wage_replacement: 6000\n")
        self.assertLess(b["total_range"][0], a["total_range"][0])
        self.assertIn("Lohnersatzleistungen", elster_sheet.build(b))
        self.assertEqual(b["deadline"]["applies"], "regular")
        tax = "## D\n- Kurzarbeitergeld, Elterngeld or other wage replacement received: 6000 EUR\n"
        self.assertTrue(any("Wage replacement" in m for _, m in consistency.check_inputs(tax, summary.parse_inputs(BASE))))


class ChurchTaxTests(unittest.TestCase):
    def test_withheld_church_tax_is_deducted(self):
        s = run_docs(BASE.replace("church_rate: 0", "church_rate: 0.09"), DOCS + "- kirchensteuer: 800\n")
        self.assertEqual(s["estimate"]["certain_only"]["zve"], run()["estimate"]["certain_only"]["zve"] - 800 + 72)


class DayTests(unittest.TestCase):
    def test_impossible_days(self):
        s = run(BASE + "- office_days: 200\n- home_office_days: 150\n- km_one_way: 5\n")
        self.assertTrue(any("add up to 350" in o for o in s["open_items"]))
        with self.assertRaises(ValueError):
            run(BASE + "- office_days: 200\n- home_office_days: 200\n")
        ok = run(BASE + "- bundesland: BY\n- office_days: 50\n- vacation_days: 30\n- sick_days: 5\n- km_one_way: 5\n")
        self.assertFalse(any("add up" in o for o in ok["open_items"]))


class GuardTests(unittest.TestCase):
    def test_copy_with_target_flag(self):
        for cmd in ("cp -t /tmp private/a.md", "cp --target-directory=/tmp private/a.md"):
            self.assertEqual(run_hook({"tool_name": "Bash", "tool_input": {"command": cmd}}), 2, cmd)


if __name__ == "__main__":
    unittest.main()
