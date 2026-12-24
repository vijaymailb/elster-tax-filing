"""Business trips, second home abroad, alimony, training, pension, union fees. Values worked out by hand; fictional."""
import unittest

from taxhelper import calc, elster_sheet, summary
from tests.test_v041 import BASE, run


class CalculatorTests(unittest.TestCase):
    def test_business_trip(self):
        r = calc.business_trip(2026, km=500, tickets=40, lodging=200, full_days=2, partial_days=4, breakfasts=2, mains=1, reimbursed=100)
        # 150 + 40 travel; meals 56 + 56 - 2 x 5.60 - 11.20 = 89.60
        self.assertEqual((r["travel"], r["meals"], r["deductible"]), (190, 89.6, 379.6))
        self.assertEqual(calc.business_trip(2026, km=100, own_car=False)["travel"], 20)
        with self.assertRaises(ValueError):
            calc.business_trip(2026, full_days=1, abroad=True)
        self.assertEqual(calc.business_trip(2026, full_days=2, abroad=True, full_rate=50)["meals"], 100)

    def test_second_home_abroad(self):
        self.assertEqual(calc.second_home(2026, 2, 2500, abroad=True)["rent"], 4000)
        self.assertEqual(calc.second_home(2025, 2, 2500, abroad=True)["rent"], 5000)
        self.assertEqual(calc.second_home(2025, 2, 2500)["rent"], 2000)

    def test_alimony_and_training(self):
        self.assertEqual(calc.alimony(2026, 20000, 1000)["deductible"], 14805)
        self.assertEqual(calc.training(2026, [7000, 2000])["deductible"], 8000)

    def test_pension(self):
        self.assertEqual(calc.other_income(2026, [{"amount": 10000, "start": 2026}])["taxable_total"], 8298)  # 84% - 102
        self.assertEqual(calc.other_income(2026, [{"amount": 10000, "start": 2025}])["taxable_total"], 8248)  # 83.5% - 102
        self.assertEqual(calc.other_income(2026, [{"amount": 10000, "start": 2015, "allowance": 2500}])["taxable_total"], 7398)
        two = [{"amount": 10000, "start": 2015, "allowance": 0, "owner": o} for o in ("me", "spouse")]
        self.assertEqual(calc.other_income(2026, two)["taxable_total"], 19796)
        for bad in ({"start": 2015}, {"start": 2027}, {"start": 2026, "owner": "dog"}):
            with self.assertRaises(ValueError):
                calc.other_income(2026, [dict({"amount": 100}, **bad)])

    def test_union_fees_on_top_from_2026(self):
        self.assertEqual(calc.zve(2026, 50000, union_fees=300)["werbungskosten_used"], 1530)
        self.assertEqual(calc.zve(2025, 50000, union_fees=300)["werbungskosten_used"], 1230)
        self.assertEqual(calc.zve(2025, 50000, werbungskosten=1500, union_fees=300)["werbungskosten_used"], 1800)


class SummaryTests(unittest.TestCase):
    def test_all_lines_flow_into_the_estimate(self):
        a = run()["estimate"]["certain_only"]["zve"]
        s = run(BASE + "- union_fees: 300\n- business_trip: name=Fair,km=5000\n- alimony: name=Ex,paid=6000\n"
                "- training: name=Me,costs=1000\n- pension: name=P,amount=10000,start=2026,kv_pv=1000,owner=spouse\n")
        # work costs 1500 + 300 instead of 1230; Sonderausgaben 7000 instead of 72; pension + 8298 - 1000
        self.assertEqual(s["estimate"]["certain_only"]["zve"], a - 570 - 6928 + 8298 - 1000)
        self.assertEqual(s["deadline"]["applies"], "regular")
        sheet, md = elster_sheet.build(s), summary.to_markdown(s)
        for w in ("Anlage R", "Reisekosten", "Anlage U", "Berufsausbildungskosten", "Berufsverbaenden"):
            self.assertIn(w, sheet)
        for w in ("Business trips", "Union fees", "Alimony", "First training", "Pension"):
            self.assertIn(w, md)

    def test_wrong_combinations(self):
        single = BASE.replace("joint: yes", "joint: no")
        for text in (single + "- pension: amount=1,start=2026,owner=spouse\n", BASE + "- spouse_union_fees: 5\n",
                     single + "- training: costs=1\n- training: costs=1\n"):
            with self.assertRaises(ValueError):
                run(text)

    def test_flags_in_records(self):
        r = summary.parse_inputs("- business_trip: km=10,own_car=no,abroad\n- disability: name=X,helpless=no,degree=20")
        self.assertEqual((r["business_trip"][0]["own_car"], r["business_trip"][0]["abroad"]), (False, True))
        with self.assertRaises(ValueError):
            summary.parse_inputs("- disability: name=X,helpless=no")


if __name__ == "__main__":
    unittest.main()
