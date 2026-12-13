import unittest
from taxhelper import calc


class CalcTests(unittest.TestCase):
    def test_commute_2025_split_rate(self):
        r = calc.commute(2025, 30, 200)
        # 20*0.30 + 10*0.38 = 9.80 per day
        self.assertAlmostEqual(r["per_day"], 9.80)
        self.assertAlmostEqual(r["amount"], 1960.00)

    def test_commute_2026_flat_rate(self):
        r = calc.commute(2026, 30, 200)
        self.assertAlmostEqual(r["amount"], 30 * 0.38 * 200)

    def test_commute_truncates_km(self):
        self.assertEqual(calc.commute(2026, 12.9, 1)["km_counted"], 12)

    def test_commute_cap_without_car(self):
        r = calc.commute(2026, 60, 220, uses_car=False)
        self.assertEqual(r["amount"], 4500)
        self.assertEqual(r["warnings"], [])  # 2026 commute figures are verified in the statute
        self.assertTrue(calc.homeoffice(2025, 10)["warnings"])  # home office figures are still only reported

    def test_homeoffice_cap(self):
        self.assertEqual(calc.homeoffice(2025, 300)["amount"], 1260)
        self.assertEqual(calc.homeoffice(2025, 100)["amount"], 600)

    def test_compare_below_pauschbetrag(self):
        r = calc.compare_werbungskosten(2025, 500, 300, 100)
        self.assertFalse(r["itemise"])
        self.assertEqual(r["extra_deduction_over_pauschbetrag"], 0)

    def test_compare_above_pauschbetrag(self):
        r = calc.compare_werbungskosten(2025, 1500, 600, 200)
        self.assertTrue(r["itemise"])
        self.assertEqual(r["extra_deduction_over_pauschbetrag"], 1070)

    def test_household_caps(self):
        r = calc.household(2025, handwerker_labour=10000, services_labour=30000)
        self.assertEqual(r["handwerker_reduction"], 1200)
        self.assertEqual(r["services_reduction"], 4000)

    def test_unterhalt_vietnam_2025(self):
        r = calc.unterhalt(2025, country="vietnam", paid=2400)
        self.assertEqual(r["group"], 4)
        self.assertEqual(r["max_per_person"], 3024)
        self.assertEqual(r["deductible"], 2400)
        self.assertTrue(any("unterhalt_hoechstbetrag" in w for w in r["warnings"]))

    def test_earlier_years(self):
        self.assertEqual(calc.income_tax(2023, 10908)["income_tax"], 0)
        self.assertEqual(calc.income_tax(2024, 11784)["income_tax"], 0)  # 11,784 not 11,604
        self.assertGreater(calc.income_tax(2024, 11800)["income_tax"], 0)
        self.assertEqual(calc.splitting(2024, 23568)["tax_joint"], 0)
        self.assertEqual(calc.homeoffice(2023, 300)["amount"], 1260)
        self.assertAlmostEqual(calc.commute(2024, 30, 200)["amount"], (20 * 0.30 + 10 * 0.38) * 200)

    def test_unterhalt_earlier_years(self):
        r = calc.unterhalt(2024, country="vietnam", paid=5000)
        self.assertEqual(r["max_per_person"], 2946)
        self.assertTrue(any("Before 2025" in w for w in r["warnings"]))
        with self.assertRaises(ValueError):
            calc.unterhalt(2023, country="vietnam", paid=100)  # 2023 list not built in: pass --group
        self.assertEqual(calc.unterhalt(2023, group=4, paid=5000)["max_per_person"], 2727)

    def test_unterhalt_capped(self):
        self.assertEqual(calc.unterhalt(2025, group=4, paid=6000)["deductible"], 3024)

    def test_unterhalt_own_income_reduces_cap(self):
        r = calc.unterhalt(2025, group=4, paid=6000, own_income=1000)
        # threshold 624 * 0.25 = 156; reduction 844; cap 3024 - 844 = 2180
        self.assertEqual(r["max_after_own_income"], 2180)
        self.assertEqual(r["deductible"], 2180)

    def test_unterhalt_shared_with_siblings(self):
        r = calc.unterhalt(2025, group=4, paid=2000, other_supporters_paid=2000)
        self.assertEqual(r["deductible"], 1512)

    def test_unterhalt_bad_input(self):
        with self.assertRaises(ValueError):
            calc.unterhalt(2025, paid=100)  # no group or country
        with self.assertRaises(ValueError):
            calc.unterhalt(2025, country="atlantis", paid=100)
        with self.assertRaises(ValueError):
            calc.unterhalt(2025, group=4, paid=-5)

    def test_tax_zero_up_to_grundfreibetrag(self):
        self.assertEqual(calc.income_tax(2025, 12096)["income_tax"], 0)
        self.assertEqual(calc.income_tax(2026, 12348)["income_tax"], 0)
        self.assertGreater(calc.income_tax(2026, 12400)["income_tax"], 0)

    def test_tax_is_continuous_and_monotonic(self):
        for year, bounds in ((2023, (10908, 15999, 62809, 277825)), (2024, (11784, 17005, 66760, 277825)),
                             (2025, (12096, 17443, 68480, 277825)), (2026, (12348, 17799, 69878, 277825))):
            prev = -1
            for b in bounds[1:]:
                lo, hi = calc.income_tax(year, b)["income_tax"], calc.income_tax(year, b + 1)["income_tax"]
                self.assertLessEqual(abs(hi - lo), 1, f"jump at {b} in {year}")
            for x in range(0, 300000, 997):
                t = calc.income_tax(year, x)["income_tax"]
                self.assertGreaterEqual(t, prev)
                prev = t

    def test_tax_known_rates(self):
        # top of zone 4 is taxed at 42%, zone 5 at 45% on the margin
        d = calc.income_tax(2026, 100001)["income_tax"] - calc.income_tax(2026, 100000)["income_tax"]
        self.assertIn(d, (0, 1))
        self.assertAlmostEqual(calc.income_tax(2026, 100000)["income_tax"], 0.42 * 100000 - 11135.63, delta=1)
        self.assertAlmostEqual(calc.income_tax(2025, 300000)["income_tax"], 0.45 * 300000 - 19246.67, delta=1)

    def test_splitting_non_working_spouse(self):
        r = calc.splitting(2025, 70000)
        self.assertEqual(r["tax_separate"], calc.income_tax(2025, 70000)["income_tax"])
        self.assertLess(r["tax_joint"], r["tax_separate"])
        self.assertEqual(r["saving_joint"], r["tax_separate"] - r["tax_joint"])
        self.assertEqual(r["better"], "joint")
        self.assertEqual(r["grundfreibetrag_joint"], 24192)

    def test_splitting_equal_incomes_no_advantage(self):
        r = calc.splitting(2025, 80000, zve_spouse=40000)
        self.assertLessEqual(abs(r["saving_joint"]), 2)

    def test_splitting_zero_tax_under_double_grundfreibetrag(self):
        self.assertEqual(calc.splitting(2026, 24696)["tax_joint"], 0)

    def test_splitting_bad_input(self):
        with self.assertRaises(ValueError):
            calc.splitting(2025, -1)
        with self.assertRaises(ValueError):
            calc.income_tax(2025, -5)

    def test_unknown_year(self):
        with self.assertRaises(KeyError):
            calc.commute(2019, 10, 10)

    def test_negative_input(self):
        with self.assertRaises(ValueError):
            calc.commute(2025, -1, 10)
        with self.assertRaises(ValueError):
            calc.homeoffice(2025, -5)
        with self.assertRaises(ValueError):
            calc.compare_werbungskosten(2025, -1)
        with self.assertRaises(ValueError):
            calc.household(2025, services_labour=-10)


    def test_refund_single_basic(self):
        r = calc.refund(2025, 44000, withheld_lohnsteuer=8900)
        self.assertEqual(r["income_tax"], calc.income_tax(2025, 44000)["income_tax"])
        self.assertEqual(r["soli"], 0.0)  # below the Freigrenze
        self.assertAlmostEqual(r["refund"], 8900 - r["income_tax"], places=2)

    def test_refund_soli_zone_and_cap(self):
        r = calc.refund(2026, 90000)
        tax = r["income_tax"]
        self.assertGreater(tax, 20350)
        self.assertAlmostEqual(r["soli"], min(0.055 * tax, 0.119 * (tax - 20350)), delta=0.01)
        self.assertEqual(calc.refund(2026, 20000)["soli"], 0.0)

    def test_refund_joint_and_church(self):
        j = calc.refund(2025, 60000, joint=True, church_rate=0.09)
        self.assertEqual(j["income_tax"], calc.splitting(2025, 60000)["tax_joint"])
        self.assertAlmostEqual(j["church_tax"], j["income_tax"] * 0.09, places=2)
        with self.assertRaises(ValueError):
            calc.refund(2025, 1000, church_rate=0.1)

    def test_refund_additional_payment_sign(self):
        r = calc.refund(2025, 50000, withheld_lohnsteuer=0)
        self.assertLess(r["refund"], 0)
        self.assertEqual(r["result"], "additional payment")


if __name__ == "__main__":
    unittest.main()


class ZveAndWorkdaysTests(unittest.TestCase):
    def test_zve_uses_pauschbetraege(self):
        r = calc.zve(2024, 50000)
        self.assertEqual(r["zve"], 50000 - 1230 - 36)

    def test_zve_itemised_beats_pauschbetrag(self):
        self.assertEqual(calc.zve(2024, 50000, werbungskosten=3000)["werbungskosten_used"], 3000)

    def test_children_guenstigerpruefung_and_warns_unverified(self):
        r = calc.zve(2024, 200000, joint=True, children=2)
        self.assertEqual(r["guenstigerpruefung"], "Kinderfreibetrag")
        self.assertEqual(r["kindergeld_addback"], r["kindergeld_received"])
        self.assertTrue(any("kinderfreibetrag" in w for w in r["warnings"]))

    def test_refund_kindergeld_addback_lowers_refund(self):
        a = calc.refund(2024, 40000, withheld_lohnsteuer=9000)["refund"]
        b = calc.refund(2024, 40000, withheld_lohnsteuer=9000, kindergeld_addback=500)["refund"]
        self.assertAlmostEqual(a - b, 500, delta=0.01)

    def test_commute_days_holidays(self):
        from taxhelper import workdays
        self.assertEqual(workdays.easter(2024).isoformat(), "2024-03-31")
        by = workdays.holidays(2024, "BY")
        self.assertIn(__import__("datetime").date(2024, 1, 6), by)
        self.assertNotIn(__import__("datetime").date(2024, 10, 31), by)
        r = workdays.commute_days(2024, "NW", vacation_days=30, sick_days=5, home_office_days=10)
        self.assertEqual(r["commute_days_estimate"], r["working_days_after_holidays"] - 45)
        with self.assertRaises(ValueError):
            workdays.commute_days(2024, "XX")
