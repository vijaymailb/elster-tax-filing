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
        self.assertTrue(any("commute_cap_without_car" in w for w in r["warnings"]))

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

    def test_unterhalt_india_2025(self):
        r = calc.unterhalt(2025, country="india", paid=2400)
        self.assertEqual(r["group"], 4)
        self.assertEqual(r["max_per_person"], 3024)
        self.assertEqual(r["deductible"], 2400)
        self.assertTrue(any("unterhalt_hoechstbetrag" in w for w in r["warnings"]))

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


if __name__ == "__main__":
    unittest.main()
