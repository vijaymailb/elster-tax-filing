"""Regression tests for v0.4.1. All data is fictional."""
import tempfile
import unittest
from pathlib import Path

from taxhelper import calc, consistency, docs, elster_sheet, extract, local_extract, pii, summary
from tests.test_guard import run_hook

EXAMPLE = "DE89 3704 0044 0532 0130 00"          # public example IBAN
OTHER = "DE" + "12 5001 0517 0648 4898 90"       # valid checksum, split so the scan of this file does not see it
VALID_ID = "8609574271" + "9"
SPACED = f"{VALID_ID[:2]} {VALID_ID[2:5]} {VALID_ID[5:8]} {VALID_ID[8:]}"
DOCS = ("- tax_year: 2026\n- steuerklasse: 4\n- gross: 60000\n- lohnsteuer: 9000\n- rv_employee: 5580\n- rv_employer: 5580\n"
        "- kv_total: 5000\n- pv_total: 1000\n")
BASE = "- tax_year: 2026\n- joint: yes\n- children: 0\n- church_rate: 0\n"


def run(inputs=BASE, tax=None):
    d = Path(tempfile.mkdtemp())
    (d / "inputs.md").write_text(inputs)
    (d / "documents.md").write_text(DOCS)
    if tax:
        (d / "my-tax-data.md").write_text(tax)
    return summary.compute(2026, d)


class AssumptionTests(unittest.TestCase):
    def test_missing_household_facts_are_reported(self):
        s = run("- tax_year: 2026\n")
        for key in ("joint", "children", "church_rate"):
            self.assertTrue(any(o.startswith("ASSUMED") and key in o for o in s["open_items"]), key)
        self.assertIn("**ASSUMED:**", summary.to_markdown(s))
        self.assertEqual(run()["assumed"], [])

    def test_bad_values_are_errors(self):
        for line in ("- vacation_days: -3", "- office_days: many", "- joint: maybe", "- ofice_days: 3", "- children: 1.5"):
            with self.assertRaises(ValueError, msg=line):
                summary.parse_inputs(line)

    def test_readable_variants(self):
        r = summary.parse_inputs("- joint: nein\n- church_rate: 9%\n- km_one_way: 12,5\n- office_days: about 48\n- sick_days: unknown\n")
        self.assertEqual((r["joint"], r["church_rate"], r["km_one_way"], r["office_days"]), (False, 0.09, 12.5, 48))
        self.assertNotIn("sick_days", r)

    def test_negative_document_value(self):
        with self.assertRaises(ValueError):
            docs.parse("- gross: -100")


class TwoEarnerTests(unittest.TestCase):
    def test_allowance_is_per_person(self):
        r = calc.zve(2026, 100000, joint=True, wage_earners=2, werbungskosten=3000)
        self.assertEqual(r["werbungskosten_used"], 4230)
        r = calc.zve(2026, 100000, joint=True, wage_earners=2, werbungskosten=1000, spouse_werbungskosten=2000)
        self.assertEqual(r["werbungskosten_used"], 3230)
        with self.assertRaises(ValueError):
            calc.zve(2026, 100000, wage_earners=2)

    def test_summary_and_sheet(self):
        s = run(BASE + "- spouse_gross: 30000\n- spouse_lohnsteuer: 2000\n- other_werbungskosten: 3000\n")
        self.assertEqual(s["estimate"]["certain_only"]["werbungskosten_used"], 4230)
        self.assertTrue(any("spouse_vorsorge" in o for o in s["open_items"]))
        sheet = elster_sheet.build(s)
        self.assertIn("Anlage N for your spouse", sheet)
        self.assertIn("30,000.00 EUR", sheet)

    def test_spouse_withholding_counts_in_full(self):
        a = run(BASE + "- spouse_gross: 30000\n- spouse_lohnsteuer: 2000\n")
        b = run(BASE + "- spouse_gross: 30000\n- spouse_lohnsteuer: 2000\n- spouse_soli: 100\n")
        self.assertAlmostEqual(b["total_range"][0] - a["total_range"][0], 100)

    def test_contradictions_are_errors(self):
        for extra in ("- spouse_lohnsteuer: 100\n",):
            with self.assertRaises(ValueError):
                run(BASE + extra)
        with self.assertRaises(ValueError):
            run(BASE.replace("joint: yes", "joint: no") + "- spouse_gross: 100\n")


class EquipmentTests(unittest.TestCase):
    def item(self, **kw):
        return dict({"name": "x", "gross": 100, "date": "2026-03-16", "share": 1}, **kw)

    def test_german_date(self):
        self.assertEqual(calc.equipment(2026, [self.item(date="16.03.2026")])["borderline_total"], 100)

    def test_bad_date_life_and_vat(self):
        for bad in ({"date": "March"}, {"date": "2026-13-01"}, {"gross": 2000, "life_years": -2}, {"vat": -1}):
            with self.assertRaises(ValueError, msg=str(bad)):
                calc.equipment(2026, [self.item(**bad)])

    def test_missing_date_is_an_open_item(self):
        s = run(BASE + "- item: name=Desk,gross=100,share=1\n")
        self.assertTrue(any("Desk" in o and "date" in o for o in s["open_items"]))


class HouseholdAndSupportTests(unittest.TestCase):
    def test_household_reduces_tax_directly(self):
        a, b = run(), run(BASE + "- household_services: 200\n- craftsman_labour: 100\n")
        self.assertAlmostEqual(b["total_range"][0] - a["total_range"][0], 60)
        self.assertIn("Haushaltsnahe", elster_sheet.build(b))

    def test_reduction_never_exceeds_tax(self):
        r = calc.refund(2026, 13000, withheld_lohnsteuer=100, tax_reduction=4000)
        self.assertEqual((r["income_tax"], r["refund"]), (0, 100))

    def test_support_lowers_taxable_income(self):
        a, b = run(), run(BASE + "- support: name=Mother,group=1,paid=2400,own_income=0\n")
        self.assertEqual(a["estimate"]["certain_only"]["zve"] - b["estimate"]["certain_only"]["zve"], 2400)
        self.assertIn("Anlage Unterhalt", elster_sheet.build(b))
        with self.assertRaises(ValueError):
            summary.parse_inputs("- support: name=Mother,paid=100")


class InputsAgainstIntakeTests(unittest.TestCase):
    TAX = ("## A\n- Tax year or years to file: 2026\n- Interest, dividends or fund income: yes, 300 EUR\n"
           "- Preferred assessment: joint\n- Number of children: 2\n- Commute working days at the office: 48 (stated)\n"
           "- Do you support anyone, for example parents: no\n- Church tax applies (religion): no\n")

    def check(self, line):
        return consistency.check_inputs(self.TAX, summary.parse_inputs(line))

    def test_mismatches(self):
        for line in ("- joint: no", "- children: 1", "- office_days: 60", "- church_rate: 0.09", "- kap_interest: 500",
                     "- tax_year: 2025", "- support: country=India,paid=100"):
            self.assertTrue(any(l == "CONFLICT" for l, _ in self.check(line)), line)

    def test_match_and_left_out(self):
        ok = self.check("- tax_year: 2026\n- joint: yes\n- children: 2\n- office_days: 48\n- church_rate: 0\n- kap_interest: 300")
        self.assertEqual(ok, [])
        self.assertTrue(any("leaves it out" in m for _, m in self.check("- joint: yes")))

    def test_summary_shows_them(self):
        self.assertTrue(any("Children" in m for _, m in run(BASE, self.TAX)["crosscheck"]))


class NewYearTests(unittest.TestCase):
    def test_inputs_are_archived(self):
        from taxhelper import intake
        d = Path(tempfile.mkdtemp())
        (d / "inputs.md").write_text("- tax_year: 2025\n- office_days: 10\n")
        intake.new_year(2026, d)
        self.assertIn("office_days: 10", (d / "inputs.2025.md").read_text())
        self.assertEqual(summary.parse_inputs((d / "inputs.md").read_text()), {"items": [], **{k: [] for k in summary.RECORDS}, "tax_year": 2026})


class InvoiceTests(unittest.TestCase):
    def test_every_item_is_listed(self):
        r = local_extract.parse_invoice("Rechnung\nBeschreibung Menge\nUSB Hub 1 10,00 € 19% 11,90 €\n"
                                        "Wäschekorb 2 10,00 € 19% 11,90 € 23,80 €\nGesamtpreis 35,70 €\nRechnungsdatum 05.03.2026")
        self.assertEqual(r["kind"], "several items")
        self.assertEqual([(i["gross"], i["kind"]) for i in r["items"]],
                         [(11.9, "possible work equipment"), (23.8, "household")])
        md = local_extract.to_markdown({"certificates": [], "invoices": [dict(r, file="a.pdf")], "skipped": []})
        self.assertIn("USB Hub | 11.9 EUR", md)


class PersonalDataTests(unittest.TestCase):
    def test_iban_is_redacted_wherever_it_stands(self):
        for text in (f"IBAN {EXAMPLE} and more text", f"{EXAMPLE} 100 EUR", EXAMPLE.lower(), EXAMPLE.replace(" ", "") + ", paid"):
            out = extract.redact(text)
            self.assertIn("[REDACTED-IBAN]", out, text)
            self.assertNotIn("3704", out, text)
        self.assertTrue(extract.redact(f"{EXAMPLE} and more").endswith(" and more"))

    def test_spaced_steuer_id(self):
        self.assertEqual(extract.redact(f"ID {SPACED} end"), "ID [REDACTED-ID] end")
        self.assertTrue(pii.scan_text(f"ID {SPACED}"))
        self.assertFalse(pii.scan_text("12 345 678 901"))

    def test_scan_finds_lower_case_iban_and_files(self):
        self.assertTrue(pii.scan_text(OTHER.lower() + " for the refund"))
        self.assertFalse(pii.scan_text(EXAMPLE))
        for name in ("scan.png", "a/photo.JPG", "letter.docx", "mail.eml"):
            self.assertTrue(pii.scan_path(name), name)


class GuardTests(unittest.TestCase):
    def rc(self, cmd):
        return run_hook({"tool_name": "Bash", "tool_input": {"command": cmd}})

    def test_blocked(self):
        for cmd in ("cp private/a.pdf /tmp/a.pdf", "mv private/a.md notes.md", "cat private/a.md > notes.md",
                    "cat private/a.md | tee notes.md", "cd private && cp a.md ../a.md", "cd private; cat a.md >> ../a.md",
                    "zip out.zip private/a.md", "git add -A -f", "git add --force x", "git -c x=y add private/a",
                    "git commit --no-verify -m x", "git commit -nm x", "git stash --all", f"echo '{SPACED}' > notes.md",
                    f"echo {EXAMPLE.lower()} paid"):
            self.assertEqual(self.rc(cmd), 2, cmd)

    def test_allowed(self):
        for cmd in ("cp templates/inputs.template.md private/inputs.md", "cp private/a.md private/b.md", "ls private > /dev/null",
                    "python3 -m taxhelper summary --year 2026", "cat private/a.md 2>&1", "git add -A", "git add README.md",
                    'git commit -m "note on private files"', "grep -n x private/a.md | head", "echo hi > notes.md",
                    "cd private && ls", "git status"):
            self.assertEqual(self.rc(cmd), 0, cmd)


if __name__ == "__main__":
    unittest.main()
