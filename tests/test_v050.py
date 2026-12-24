"""Family, medical, disability and second-household calculators. Expected values worked out by hand; fictional data."""
import unittest

from taxhelper import calc, consistency, elster_sheet, summary
from tests.test_v041 import BASE, run

SINGLE = "- tax_year: 2026\n- joint: no\n- children: 2\n- kindergeld_months: 12\n- child_share: 0.5\n- church_rate: 0\n"


class CalculatorTests(unittest.TestCase):
    def test_single_parent_relief(self):
        self.assertEqual(calc.family(2026, True, 1)["single_parent_relief"], 4260)
        self.assertEqual(calc.family(2026, True, 3, months=6)["single_parent_relief"], 2370)  # (4260 + 2 x 240) / 2
        with self.assertRaises(ValueError):
            calc.family(2026, True, 0)

    def test_childcare_changed_in_2025(self):
        self.assertEqual(calc.family(2024, childcare=[3000])["childcare_deductible"], 2000)
        self.assertEqual(calc.family(2024, childcare=[9000])["childcare_deductible"], 4000)
        self.assertEqual(calc.family(2026, childcare=[3000, 9000])["childcare_per_child"], [2400, 4800])

    def test_school_fees(self):
        self.assertEqual(calc.family(2026, school_fees=[2400, 20000])["school_fees_deductible"], 5720)

    def test_own_burden_step_by_step(self):
        # 15,340 x 5% + 35,790 x 6% + 8,870 x 7% = 767 + 2,147.40 + 620.90 = 3,535.30
        self.assertEqual(calc.medical(2026, 5000, 60000)["own_burden"], 3535)
        # one child: 306.80 + 1,073.70 + 354.80 = 1,735.30
        self.assertEqual(calc.medical(2026, 5000, 60000, children=1)["deductible"], 3265)
        self.assertEqual(calc.medical(2026, 100, 60000)["deductible"], 0)
        # joint, no children: 613.60 + 1,789.50 + 532.20 = 2,935.30; three children: 153.40 + 357.90 + 177.40 = 688.70
        self.assertEqual(calc.medical(2026, 5000, 60000, joint=True)["own_burden"], 2935)
        self.assertEqual(calc.medical(2026, 5000, 60000, children=3)["own_burden"], 688)

    def test_disability_and_care(self):
        r = calc.disability(2026, [{"degree": 55}, {"degree": 15}, {"helpless": True, "share": 0.5, "travel": "severe"}],
                            [{"grade": 3, "caregivers": 2}, {"grade": 5}, {"grade": 1}])
        self.assertEqual(r["allowance_total"], 1140 + 0 + 3700 + 550 + 1800 + 0)
        self.assertEqual(r["travel_flat_rate_total"], 2250)
        for bad in ({"degree": 120}, {"degree": 50, "share": 2}, {"degree": 50, "travel": "bus"}):
            with self.assertRaises(ValueError):
                calc.disability(2026, [bad])

    def test_second_home(self):
        r = calc.second_home(2026, 12, 1200, trips=40, km=300, meal_full_days=50, meal_partial_days=10, other=500, reimbursed=1000)
        self.assertEqual((r["rent"], r["trips_home"], r["meals"]), (12000, 4560, 1540))
        self.assertEqual(r["deductible"], 17600)
        self.assertEqual(calc.second_home(2025, 1, 500, trips=4, km=100)["trips_home"], 145.6)  # 4 x (20 x 0.30 + 80 x 0.38)
        for bad in ({"trips": 60}, {"meal_full_days": 100}):
            with self.assertRaises(ValueError):
                calc.second_home(2026, 12, 500, **bad)


class SummaryTests(unittest.TestCase):
    def test_single_parent_with_everything(self):
        text = SINGLE + ("- single_parent: yes\n- childcare: name=A,costs=3000\n- school_fees: name=B,costs=2400\n"
                         "- medical_costs: 6000\n- disability: name=Me,degree=50\n- care: name=Mother,grade=2\n"
                         "- second_home: name=Flat,months=6,rent=800\n")
        s = run(text)
        est = s["estimate"]["certain_only"]
        # income 60000 - 4800 - 4500 = 50700; burden 2 children 306.80 + 35360 x 3% = 1,367.60; medical 4,633
        self.assertEqual(est["medical_deductible"], 4633)
        vorsorge = s["vorsorge"]["total_deductible"]
        self.assertEqual(s["estimate"]["certain_only"]["zve"], int(50700 - 2400 - 720 - 4633 - 1140 - 600 - vorsorge))
        sheet, md = elster_sheet.build(s), summary.to_markdown(s)
        for word in ("Alleinerziehende", "Kinderbetreuungskosten", "Schulgeld", "Krankheitskosten", "Behinderten-Pauschbetrag",
                     "Pflege-Pauschbetrag", "Doppelte Haushaltsfuehrung"):
            self.assertIn(word, sheet)
        for word in ("Single-parent relief", "own burden", "Second household"):
            self.assertIn(word, md)

    def test_wrong_combinations(self):
        for extra in ("- single_parent: yes\n", "- childcare: costs=100\n"):
            with self.assertRaises(ValueError):
                run(BASE + extra)
        for line in ("- care: name=X", "- disability: name=X", "- second_home: rent=5", "- childcare: cost=5"):
            with self.assertRaises(ValueError):
                summary.parse_inputs(line)

    def test_intake_answers_left_out_are_reported(self):
        tax = ("## E\n- Moving costs for work or second household (doppelte Haushaltsführung): yes\n## H\n"
               "- Medical costs not reimbursed: 900\n## J\n- Childcare or school costs: 1200\n"
               "## B\n- Disability or care grade for you: yes, 50\n")
        found = " ".join(m for _, m in consistency.check_inputs(tax, summary.parse_inputs(BASE)))
        for word in ("Second household", "Medical costs", "Childcare", "Disability"):
            self.assertIn(word, found)

    def test_no_change_without_the_new_lines(self):
        s = run()
        self.assertEqual((s["medical_costs"], s["disability"], s["family"]["sonderausgaben_total"]), (0, None, 0))


if __name__ == "__main__":
    unittest.main()
