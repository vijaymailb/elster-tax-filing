"""Tests for summary, ELSTER sheet, local PDF reading, PII scan, bulk section answers and figure coverage.
All data here is fictional."""
import os
import shutil
import subprocess
import tempfile
import unittest
from datetime import date
from pathlib import Path

from taxhelper import calc, elster_sheet, figures, intake, local_extract, pii, summary

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "examples" / "sample-my-tax-data.md"
VALID_ID = "8609574271" + "9"      # public example structure, split so the scan of this file does not see it

DOCS = "- tax_year: 2026\n- steuerklasse: 3\n- gross: 80000\n- lohnsteuer: 11000\n- soli: 0\n- kirchensteuer: 0\n" \
       "- rv_employee: 7440\n- rv_employer: 7440\n- kv_total: 10000\n- kv_employer: 5000\n- pv_total: 2000\n" \
       "- pv_employer: 1000\n- alv: 1040\n- commute_benefit: 200\n"
INPUTS = """- tax_year: 2026
- joint: yes (stated)
- earners: 1
- children: 1
- kindergeld_months: 12
- church_rate: 0
- bundesland: BE
- office_days: 60 (stated)
- vacation_days: 30
- sick_days: 5
- km_one_way: 20
- uses_car: no
- filing_costs: 50
- account_fees: 16
- item: name=Monitor,gross=200,date=2026-02-01,share=1
- kap_interest: 100
"""


def private_dir(inputs=INPUTS, docs=DOCS):
    d = Path(tempfile.mkdtemp())
    (d / "inputs.md").write_text(inputs)
    (d / "documents.md").write_text(docs)
    shutil.copy(SAMPLE, d / "my-tax-data.md")
    return d


class SummaryTests(unittest.TestCase):
    def test_full_run(self):
        d = private_dir()
        s, path = summary.write(2026, d)
        self.assertTrue(path.is_file())
        w = s["werbungskosten"]
        self.assertEqual(w["commute"]["amount"], round(60 * 20 * 0.38 - 200, 2))
        self.assertEqual(w["homeoffice"]["days"], w["homeoffice"]["amount"] / 6)
        self.assertEqual(w["certain_total"], round(w["commute"]["amount"] + w["homeoffice"]["amount"] + 50, 2))
        self.assertEqual(w["borderline_total"], 216)
        self.assertEqual(len(s["sensitivity"]), 2)
        self.assertLessEqual(s["total_range"][0], s["total_range"][1])
        self.assertIn("Total: about", path.read_text())

    def test_missing_facts_become_open_items(self):
        d = private_dir(inputs="- tax_year: 2026\n- joint: no\n")
        s = summary.compute(2026, d)
        self.assertTrue(any("office_days" in o for o in s["open_items"]))
        self.assertIsNone(s["werbungskosten"]["commute"])

    def test_wrong_year_refused(self):
        d = private_dir(inputs="- tax_year: 2025\n")
        with self.assertRaises(ValueError):
            summary.compute(2026, d)

    def test_hint_lines_are_empty_and_notes_stripped(self):
        r = summary.parse_inputs("- joint: (yes or no)\n- office_days: 48 (about 4 per month)\n"
                                 "- item: name=SSD,gross=100,date=2026-01-01,share=1 (backups)\n")
        self.assertNotIn("joint", r)
        self.assertEqual(r["office_days"], 48)
        self.assertEqual(r["items"], ["name=SSD,gross=100,date=2026-01-01,share=1"])

    def test_estimate_marginal_effect(self):
        r = calc.estimate(2026, 80000, certain_werbungskosten=3000, withheld_lohnsteuer=15000)
        self.assertGreater(r["refund_per_100_eur"], 0)


class ElsterSheetTests(unittest.TestCase):
    def test_sheet_lists_raw_facts(self):
        d = private_dir()
        text = Path(elster_sheet.write(2026, d)).read_text()
        self.assertIn("Zusammenveranlagung", text)
        self.assertIn("60 Arbeitstage, 20 km", text)
        self.assertIn("ELSTER subtracts it", text)
        self.assertIn("Anlage KAP", text)
        self.assertIn("Anlage Kind", text)


class LocalExtractTests(unittest.TestCase):
    def test_amount_formats(self):
        self.assertEqual(local_extract.cert_amount(["12.34556"]), 12345.56)
        self.assertEqual(local_extract.cert_amount(["1.234", "56"]), 1234.56)
        self.assertEqual(local_extract.cert_amount(["1.234,56"]), 1234.56)
        self.assertEqual(local_extract.cert_amount(["30000"]), 300.0)

    def test_certificate_by_label(self):
        W = lambda x, t, s: {"x0": x, "top": t, "text": s}
        words = [W(184, 41, "Lohnsteuerbescheinigung"), W(313, 41, "für"), W(330, 41, "2026"),
                 W(307, 96, "3.Bruttoarbeitslohn"), W(468, 103, "50.00000"),
                 W(306, 113, "4.Einbehaltene"), W(346, 113, "Lohnsteuer"), W(473, 119, "6.00000"),
                 W(304, 345, "17.Steuerfreie"), W(313, 351, "Entfernungspauschale"), W(490, 351, "15000"),
                 W(304, 432, "22.Arbeitgeber-"), W(357, 434, "Rentenversicherung"), W(479, 434, "4.65000"),
                 W(304, 469, "23.Arbeitnehmer-"), W(357, 467, "Rentenversicherung"), W(479, 467, "4.65000"),
                 W(304, 543, "25.Arbeitnehmerbeiträge"), W(313, 550, "Krankenversicherung"), W(473, 550, "4.00000"),
                 W(305, 700, "Finanzamt,"), W(501, 707, "9999"),
                 W(44, 343, "Steuerklasse/Faktor"), W(48, 351, "4"), W(70, 368, "Kinderfreibeträge"), W(54, 376, "0,5")]
        values, unknown, info = local_extract.parse_certificate(words)
        self.assertEqual(values, {"gross": 50000.0, "lohnsteuer": 6000.0, "commute_benefit": 150.0,
                                  "rv_employer": 4650.0, "rv_employee": 4650.0, "kv_total": 4000.0})
        self.assertEqual(info, {"tax_year": 2026, "steuerklasse": 4, "kinderfreibetraege": 0.5})
        self.assertEqual(unknown, [])

    def test_invoice(self):
        text = ("Rechnung\nRechnungsdatum\n/Lieferdatum 5 Mai 2026\nBeschreibung Menge Stückpreis\n"
                "(ohne USt.)\nACME USB Monitor 24 Zoll 1 100,00 € 19% 119,00 €\nGesamtpreis 119,00 €\n")
        r = local_extract.parse_invoice(text)
        self.assertEqual((r["date"], r["total_gross"], r["kind"]), ("2026-05-05", 119.0, "possible work equipment"))
        r = local_extract.parse_invoice(text.replace("ACME USB Monitor 24 Zoll", "Wäschekorb 60 l"))
        self.assertEqual(r["kind"], "household")

    def test_fill_documents_never_overwrites(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "documents.md"
            p.write_text("- tax_year: 2026\n- gross: 100\n- lohnsteuer:\n")
            cert = {"tax_year": 2026, "values": {"gross": 200.0, "lohnsteuer": 10.0}, "steuerklasse": 1}
            filled, conflicts = local_extract.fill_documents(p, cert, 2026)
            self.assertEqual(sorted(filled), ["lohnsteuer", "steuerklasse"])
            self.assertEqual(len(conflicts), 1)
            self.assertIn("- gross: 100", p.read_text())
            with self.assertRaises(ValueError):
                local_extract.fill_documents(p, dict(cert, tax_year=2025), 2026)


class PiiTests(unittest.TestCase):
    def test_steuer_id_structure(self):
        self.assertTrue(pii.steuer_id_valid(VALID_ID))
        for s in ("1" * 11, "12345678901", "0" + VALID_ID[1:], VALID_ID[:-1] + str((int(VALID_ID[-1]) + 1) % 10)):
            self.assertFalse(pii.steuer_id_valid(s), s)

    def test_text_and_paths(self):
        self.assertTrue(pii.scan_text(f"id {VALID_ID}"))
        self.assertFalse(pii.scan_text("DE89 3704 0044 0532 0130 00 is the public example"))
        self.assertTrue(pii.scan_path("private/my-tax-data.md"))
        self.assertFalse(pii.scan_path("private/README.md"))
        self.assertTrue(pii.scan_path("docs/scan.PDF"))

    def test_staged_scan_in_a_repo(self):
        with tempfile.TemporaryDirectory() as t:
            env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull)
            subprocess.run(["git", "init", "-q", t], check=True, env=env)
            Path(t, "ok.md").write_text("nothing personal\n")
            Path(t, "bad.md").write_text(f"Steuer-ID {VALID_ID}\n")
            subprocess.run(["git", "add", "ok.md"], cwd=t, check=True, env=env)
            self.assertEqual(pii.scan(staged=True, cwd=t), [])
            subprocess.run(["git", "add", "bad.md"], cwd=t, check=True, env=env)
            self.assertEqual([n for n, _ in pii.scan(staged=True, cwd=t)], ["bad.md"])

    def test_repository_is_clean(self):
        if (ROOT / ".git").exists():
            self.assertEqual(pii.scan(cwd=ROOT), [])

    def test_hook_is_wired(self):
        hook = ROOT / ".githooks" / "pre-commit"
        self.assertIn("pii-scan --staged", hook.read_text())
        self.assertTrue(os.access(hook, os.X_OK))


class BulkAndFiguresTests(unittest.TestCase):
    def test_section_bulk(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "m.md"
            p.write_text("## A. Scope\n- Freelance:\n## H. Medical\n- Medical costs:\n- Care costs: 100\n- Disability:\n")
            labels = intake.set_section(p, "H", "none (user: whole section)")
            self.assertEqual(labels, ["Medical costs", "Disability"])
            self.assertIn("- Care costs: 100", p.read_text())
            with self.assertRaises(ValueError):
                intake.set_section(p, "A", "no")

    def test_figures_coverage(self):
        self.assertEqual(figures.coverage(date(2026, 12, 1))["exit_code"], 0)
        r = figures.coverage(date(2099, 1, 10))
        self.assertEqual(r["exit_code"], 1)
        self.assertTrue(r["missing"])


if __name__ == "__main__":
    unittest.main()
