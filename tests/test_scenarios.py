import tempfile
import unittest
from datetime import date
from pathlib import Path

from taxhelper import calc, consistency, deadlines, docs, intake

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "examples" / "sample-my-tax-data.md"
TEMPLATE = ROOT / "templates" / "my-tax-data.template.md"


class VorsorgeTests(unittest.TestCase):
    def test_employee_example(self):
        r = calc.vorsorge(2025, rv_employee=8000, rv_employer=8000, kv_total=10000, kv_employer=5000,
                          pv_total=2000, pv_employer=1000, alv=1000, employer_subsidy_persons=1)
        self.assertEqual(r["rv_deductible"], 8000)
        self.assertEqual(r["kv_deductible"], 10000 * 0.96 - 5000)
        self.assertEqual(r["pv_deductible"], 1000)
        self.assertEqual(r["alv_and_other_counted"], 0)  # basic KV/PV already above the cap
        self.assertEqual(r["total_deductible"], r["rv_deductible"] + r["basic_kv_pv"])

    def test_alv_counts_below_cap(self):
        r = calc.vorsorge(2025, kv_total=1000, kv_employer=500, pv_total=200, pv_employer=100, alv=900,
                          employer_subsidy_persons=1)
        self.assertGreater(r["alv_and_other_counted"], 0)
        self.assertLessEqual(r["basic_kv_pv"] + r["alv_and_other_counted"], 1900 + 1e-6)

    def test_warns_if_line_looks_like_employee_share(self):
        r = calc.vorsorge(2025, kv_total=5000, kv_employer=5000)
        self.assertTrue(any("employee share only" in w for w in r["warnings"]))

    def test_negative_rejected(self):
        with self.assertRaises(ValueError):
            calc.vorsorge(2025, rv_employee=-1)


class KapTests(unittest.TestCase):
    def test_withheld_on_small_interest_is_refunded(self):
        r = calc.kap(2025, 300, joint=True)
        self.assertEqual(r["tax_due_incl_soli"], 0)
        self.assertAlmostEqual(r["tax_withheld"], 79.13, delta=0.01)
        self.assertEqual(r["result"], "refund")

    def test_interest_above_allowance_has_tax_due(self):
        r = calc.kap(2025, 3000, joint=True, withheld_tax=0)
        self.assertGreater(r["tax_due_incl_soli"], 0)
        self.assertEqual(r["result"], "additional payment")

    def test_allowance_used_reduces_allowance(self):
        r = calc.kap(2025, 1500, joint=False, allowance_used=1000, withheld_tax=0)
        self.assertEqual(r["allowance_remaining"], 0)


class EstimateTests(unittest.TestCase):
    def test_range_and_borderline_effect(self):
        r = calc.estimate(2025, 90000, joint=True, certain_werbungskosten=3000, borderline_werbungskosten=500,
                          vorsorge_deductible=15000, children=2, withheld_lohnsteuer=14000)
        self.assertLessEqual(r["refund_range"][0], r["refund_range"][1])
        self.assertGreater(r["with_borderline"]["refund"], r["certain_only"]["refund"])
        self.assertNotIn("kap", r)

    def test_includes_kap(self):
        r = calc.estimate(2025, 90000, joint=True, kap_interest=300, withheld_lohnsteuer=14000)
        self.assertIn("kap", r)


class DeadlineTests(unittest.TestCase):
    def test_passed_mandatory(self):
        s = deadlines.status(2025, mandatory=True, today=date(2026, 12, 15))
        self.assertTrue(s["regular"]["passed"])
        self.assertTrue(any("passed" in w for w in s["warnings"]))

    def test_adviser_deadline_not_passed(self):
        s = deadlines.status(2025, mandatory=True, adviser=True, today=date(2026, 12, 15))
        self.assertFalse(s["applicable"]["passed"])

    def test_unknown_year(self):
        with self.assertRaises(KeyError):
            deadlines.status(1999)

    def test_weekend_deadline_moves_to_monday(self):
        s = deadlines.status(2026, mandatory=True, today=date(2027, 8, 1))
        self.assertEqual(s["regular"]["effective"], "2027-08-02")  # 31 Jul 2027 is a Saturday
        self.assertFalse(s["applicable"]["passed"])
        self.assertTrue(any("108" in w for w in s["warnings"]))

    def test_holiday_after_weekend_is_skipped(self):
        self.assertEqual(deadlines.next_working_day(date(2028, 12, 31)), date(2029, 1, 2))  # Sunday, then Neujahr

    def test_state_holiday_shift(self):
        # 1 Nov 2027 (Monday) is Allerheiligen in Bayern but not in Berlin
        self.assertEqual(deadlines.next_working_day(date(2027, 10, 31), "BY"), date(2027, 11, 2))
        self.assertEqual(deadlines.next_working_day(date(2027, 10, 31), "BE"), date(2027, 11, 1))


class IntakeToolsTests(unittest.TestCase):
    def test_new_year_archives_and_prefills(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "my-tax-data.md").write_text("- Tax year or years to file [x]: 2023\n- Other: yes\n")
            archived = intake.new_year(2025, d)
            self.assertTrue(archived.endswith("my-tax-data.2023.md"))
            self.assertIn("2025", (d / "my-tax-data.md").read_text().split("\n## A.")[1].split("\n")[1])

    def test_set_answer_and_ambiguity(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.md"
            p.write_text(TEMPLATE.read_text())
            intake.set_answer(p, "church tax applies", "no")
            self.assertIn("Church tax applies (religion) [yes or no]: no", p.read_text())
            with self.assertRaises(ValueError):
                intake.set_answer(p, "income", "x")
            with self.assertRaises(ValueError):
                intake.set_answer(p, "does not exist at all", "x")

    def test_sync_adds_missing_questions_in_place(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.md"
            lines = [l for l in SAMPLE.read_text().split("\n") if "Mobile phone used for work" not in l]
            p.write_text("\n".join(lines))
            self.assertEqual(intake.check(p)["total"], intake.check(SAMPLE)["total"])
            added = intake.sync(p)
            self.assertEqual(len(added), 1)
            text = p.read_text()
            self.assertLess(text.index("Phone and internet share"), text.index("Mobile phone used for work"))
            self.assertEqual(len(intake.check(p)["unanswered"]), 1)


class DocsAndCrosscheckTests(unittest.TestCase):
    def test_docs_parse(self):
        d = docs.parse("# x\n- gross: 12.345,67\n- steuerklasse: 3\n- unknown_key: 5\n- soli:\n")
        self.assertEqual(d, {"gross": 12345.67, "steuerklasse": 3})

    def base(self):
        return SAMPLE.read_text(encoding="utf-8")

    def levels(self, text, d=None):
        return consistency.check(text, d or {})

    def test_sample_has_no_conflict(self):
        self.assertFalse([1 for l, _ in self.levels(self.base()) if l == "CONFLICT"])

    def test_child_born_after_tax_year(self):
        lines = []
        for ln in self.base().split("\n"):
            if ln.startswith("- Each child's birth"):
                ln = "- Each child's birth date [list or n/a]: 01/2099 and 03/2015"
            lines.append(ln)
        f = self.levels("\n".join(lines))
        self.assertTrue(any(l == "CONFLICT" and "after the tax year" in m for l, m in f))

    def test_internet_without_home_days(self):
        lines = []
        for ln in self.base().split("\n"):
            if ln.startswith("- Phone and internet share"):
                ln = "- Phone and internet share for work [amount or none]: 160 EUR"
            if ln.startswith("- Home office days"):
                ln = "- Home office days: none"
            if ln.startswith("- Weekend, holiday or on-call"):
                ln = "- Weekend, holiday or on-call work done mainly at home, number of days [number or none]: none"
            lines.append(ln)
        f = self.levels("\n".join(lines))
        self.assertTrue(any("Phone or internet is claimed" in m for _, m in f))

    def test_commute_benefit_conflict(self):
        lines = []
        for ln in self.base().split("\n"):
            if ln.startswith("- Company car, Jobticket"):
                ln = "- Company car, Jobticket, Deutschlandticket or employer travel allowance [yes or no, details]: no"
            lines.append(ln)
        f = self.levels("\n".join(lines), {"commute_benefit": 294})
        self.assertTrue(any(l == "CONFLICT" and "commute benefit" in m for l, m in f))

    def test_kv_line_plausibility(self):
        f = self.levels(self.base(), {"kv_total": 5000, "kv_employer": 5000})
        self.assertTrue(any("1.5 times" in m for _, m in f))

    def test_foreign_capital_income_flag(self):
        lines = []
        for ln in self.base().split("\n"):
            if ln.startswith("- Capital income details"):
                ln = "- Capital income details, bank in Germany or abroad [details]: abroad"
            lines.append(ln)
        f = self.levels("\n".join(lines))
        self.assertTrue(any("out of scope" in m for _, m in f))


if __name__ == "__main__":
    unittest.main()
