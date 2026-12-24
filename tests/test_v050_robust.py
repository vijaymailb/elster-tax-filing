"""Robustness: random cases, duty to file, file handling and guardrails. All data is random or fictional."""
import contextlib
import io
import random
import subprocess
import tempfile
import unittest
from datetime import date
from pathlib import Path

from taxhelper import calc, cli, consistency, docs, doctor, elster_sheet, filing, intake, local_extract, summary
from tests.test_v041 import BASE, DOCS, run
from tests.helpers import run_docs


class RandomCaseTests(unittest.TestCase):
    def test_no_crash_and_sensible_results(self):
        r = random.Random(2026)
        for n in range(300):
            joint, kids = r.random() < 0.5, r.choice([0, 0, 1, 2, 3])
            g = r.randint(0, 150000)
            d = (f"- tax_year: 2026\n- gross: {g}\n- lohnsteuer: {g // 7}\n- rv_employee: {g // 11}\n- rv_employer: {g // 11}\n"
                 f"- kv_total: {g // 12}\n- pv_total: {g // 50}\n- steuerklasse: {r.randint(1, 6)}\n")
            i = f"- tax_year: 2026\n- joint: {'yes' if joint else 'no'}\n- children: {kids}\n- church_rate: {r.choice([0, .08, .09])}\n"
            for p, line in ((.3, f"medical_costs: {r.randint(0, 40000)}"), (.3, f"wage_replacement: {r.randint(0, 30000)}"),
                            (.3, f"household_services: {r.randint(0, 30000)}"), (.2, "pension: amount=9000,start=2026"),
                            (.2, f"kap_interest: {r.randint(0, 9000)}\n- kap_withheld: {r.randint(0, 2000)}"),
                            (.2, f"support: country=India,paid={r.randint(0, 9000)},months={r.randint(1, 12)}"),
                            (.4 if joint else 0, f"spouse_gross: {r.randint(1, 90000)}")):
                if r.random() < p:
                    i += f"- {line}\n"
            with self.subTest(case=n):
                s = run_docs(i, d)
                summary.to_markdown(s), elster_sheet.build(s)
                est = s["estimate"]["certain_only"]
                self.assertGreaterEqual(min(est["zve"], est["income_tax"], s["kap_refund"]), 0)
                more = run_docs(i + "- other_werbungskosten: 3000\n- sonderausgaben: 2000\n", d)
                self.assertGreaterEqual(more["total_range"][0], s["total_range"][0] - 2)  # deductions never cost tax


class DutyToFileTests(unittest.TestCase):
    def test_class_three(self):
        self.assertEqual(filing.duty(410, 3, joint=True), [])
        self.assertTrue(filing.duty(410, 3, joint=True, both_wages=True))
        self.assertTrue(filing.duty(410, 4, joint=True, both_wages=True, faktor=True))
        self.assertEqual(filing.duty(410, 4, joint=True, both_wages=True), [])
        self.assertTrue(filing.duty(410, 6))
        self.assertEqual((filing.duty(410, wage_replacement=410), len(filing.duty(410, wage_replacement=411))), ([], 1))

    def test_summary_text(self):
        d = DOCS.replace("steuerklasse: 4", "steuerklasse: 3")
        s = run_docs(BASE, d)
        self.assertEqual(s["deadline"]["applies"], "voluntary")
        self.assertIn("filing looks voluntary", summary.to_markdown(s))
        s = run_docs(BASE + "- spouse_gross: 20000\n- spouse_lohnsteuer: 3000\n", d)
        self.assertEqual(s["deadline"]["applies"], "regular")
        self.assertIn("You must file", summary.to_markdown(s))

    def test_allowance_in_elstam(self):
        self.assertTrue(run(BASE, "## D\n- Freibetrag entered in your ELStAM [yes, no or amount]: yes\n")["filing_reasons"])
        self.assertFalse(run(BASE, "## D\n- Freibetrag entered in your ELStAM [yes, no or amount]: no\n")["filing_reasons"])


class RuleTests(unittest.TestCase):
    def test_support_for_part_of_the_year(self):
        full = calc.unterhalt(2026, country="Germany", paid=20000)["deductible"]
        self.assertEqual((full, calc.unterhalt(2026, group=1, paid=20000, months=6)["deductible"]), (12348, 6174))
        # 12348 x 5 / 12 = 5145; own income 1000 in those months minus 624 x 5 / 12 = 260
        self.assertEqual(calc.unterhalt(2026, group=1, paid=20000, months=5, own_income=1000)["deductible"], 4405)

    def test_minijob_and_child_away(self):
        self.assertEqual(calc.household(2026, minijob=5000)["total_tax_reduction"], 510)
        self.assertEqual(calc.household(2026, 100, 100, 1000)["total_tax_reduction"], 240)
        self.assertEqual(calc.child_away(2026, [{"months": 5}, {"share": 0.5}])["deductible"], 1100)

    def test_costly_kap_result_is_not_counted(self):
        s = run(BASE + "- kap_interest: 5000\n- kap_withheld: 100\n")
        self.assertEqual(s["kap_refund"], 0)
        self.assertTrue(any("Anlage KAP would cost" in o for o in s["open_items"]))


class InputHandlingTests(unittest.TestCase):
    def test_number_formats(self):
        for text, want in (("1 200", 1200), ("1 200,50", 1200.5), ("1'200.50", 1200.5), ("1.200", 1200), ("12 345 678", 12345678),
                           ("48 (about 4 per month)", 48), ("yes, 12 months", 12)):
            self.assertEqual(consistency.num(text), want, text)

    def test_not_a_number(self):
        for bad in (float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                calc.income_tax(2026, bad)

    def test_misspelt_documents_line(self):
        with self.assertRaisesRegex(ValueError, "lohnsteuer"):
            docs.parse("- lohnsteur: 5000")

    def test_byte_order_mark(self):
        p = Path(tempfile.mkdtemp()) / "documents.md"
        p.write_text("- tax_year: 2026\r\n- gross: 5\r\n", encoding="utf-8-sig")
        self.assertEqual(docs.load(p, 2026), {"tax_year": 2026, "gross": 5})

    def test_damaged_pdf_is_skipped(self):
        p = Path(tempfile.mkdtemp()) / "bad.pdf"
        p.write_text("not a pdf")
        try:
            self.assertIn("bad.pdf", local_extract.scan([p])["skipped"][0])
        except ImportError:
            self.skipTest("pdfplumber not installed")

    def test_answer_stays_on_its_line(self):
        p = Path(tempfile.mkdtemp()) / "m.md"
        p.write_text("## B\n- Church:\n- Children: 2\n")
        intake.set_answer(p, "Church", "no\n- Children: 5")
        self.assertEqual(len(intake.parse(p.read_text())), 2)

    def test_new_year_twice(self):
        d = Path(tempfile.mkdtemp())
        intake.new_year(2026, d)
        before = (d / "my-tax-data.md").read_text()
        with self.assertRaises(ValueError):
            intake.new_year(2026, d)
        self.assertEqual((d / "my-tax-data.md").read_text(), before)
        for _ in range(2):
            intake.new_year(2026, d, force=True)
        self.assertEqual(len(list(d.glob("my-tax-data.2026*.md"))), 2)


class GuardrailTests(unittest.TestCase):
    def test_doctor(self):
        d = Path(tempfile.mkdtemp())
        subprocess.run(["git", "init", "-q", str(d)], check=True)
        (d / ".gitignore").write_text("private/*\n")
        (d / "private").mkdir()
        (d / "private" / "documents.md").write_text("- tax_year: 2025\n")
        (d / "private" / "inputs.md").write_text("- tax_year: 2026\n")
        fix = " ".join(m for l, m in doctor.run(d, date(2026, 12, 1)) if l == "FIX")
        self.assertIn("OFF", fix)
        self.assertIn("different years", fix)
        subprocess.run(["git", "config", "core.hooksPath", ".githooks"], cwd=d, check=True)
        (d / "private" / "documents.md").write_text("- tax_year: 2026\n")
        self.assertEqual([m for l, m in doctor.run(d, date(2026, 12, 1)) if l == "FIX"], [])

    def test_doctor_python_versions(self):
        d = Path(tempfile.mkdtemp())
        levels = [doctor.run(d, date(2026, 12, 1), version=v)[0][0] for v in ((3, 8), (3, 9), (3, 10), (3, 13))]
        self.assertEqual(levels, ["FIX", "CHECK", "OK", "OK"])

    def test_commit_message_scan(self):
        p = Path(tempfile.mkdtemp()) / "msg"
        p.write_text("fix for 8609574271" + "9")
        with contextlib.redirect_stdout(io.StringIO()):  # expected "BLOCKED" text, not a real finding
            self.assertEqual(cli.main(["pii-scan", "--message", str(p)]), 1)
            p.write_text("normal message")
            self.assertEqual(cli.main(["pii-scan", "--message", str(p)]), 0)


if __name__ == "__main__":
    unittest.main()
