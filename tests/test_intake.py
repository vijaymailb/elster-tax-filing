import tempfile
import unittest
from pathlib import Path

from taxhelper import intake

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "templates" / "my-tax-data.template.md"
SAMPLE = ROOT / "examples" / "sample-my-tax-data.md"


class IntakeTests(unittest.TestCase):
    def test_blank_template_is_fully_unanswered(self):
        r = intake.check(TEMPLATE)
        self.assertGreater(r["total"], 80)
        self.assertEqual(len(r["unanswered"]), r["total"])

    def test_sample_is_complete_and_matches_template(self):
        r = intake.check(SAMPLE)
        self.assertEqual(r["unanswered"], [])
        self.assertEqual(r["unknown"], [])
        t = [(s, l) for s, l, _ in intake.parse(TEMPLATE.read_text(encoding="utf-8"))]
        s = [(s, l) for s, l, _ in intake.parse(SAMPLE.read_text(encoding="utf-8"))]
        self.assertEqual(t, s, "sample must answer exactly the questions of the template")

    def test_partial_and_unknown(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.md"
            p.write_text("## A. Scope\n- Tax year [e.g. 2025]: 2025\n- Freelance [yes or no]:\n- Rental [yes or no]: unknown\n"
                         "- Pension [yes or no]: n/a\n")
            r = intake.check(p, template=None)
            self.assertEqual((r["total"], r["answered"]), (4, 2))
            self.assertEqual(r["unanswered"], [("A. Scope", "Freelance [yes or no]")])
            self.assertEqual(r["unknown"], [("A. Scope", "Rental [yes or no]")])
            self.assertIn("UNANSWERED", intake.format_report(r))

    def test_extra_notes_lines_are_not_counted(self):
        text = SAMPLE.read_text(encoding="utf-8") + "\n- Extra remark: something\n"
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.md"
            p.write_text(text)
            self.assertEqual(intake.check(p)["total"], intake.check(SAMPLE)["total"])

    def test_every_section_has_questions_and_missing_file(self):
        sections = {s for s, _, _ in intake.parse(TEMPLATE.read_text(encoding="utf-8"))}
        self.assertEqual({x[0] for x in sections}, set("ABCDEFGHIJKL"))
        with self.assertRaises(ValueError):
            intake.check("/nonexistent/my-tax-data.md")


if __name__ == "__main__":
    unittest.main()
