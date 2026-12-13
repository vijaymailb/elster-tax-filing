import unittest

from taxhelper import calc, laender


class LaenderTests(unittest.TestCase):
    def test_groups_2025(self):
        for name, g in [("Spain", 1), ("Spanien", 1), ("Thailand", 3), ("Vietnam", 4), ("Switzerland", 1),
                        ("vietnam", 4), ("USA", 1), ("Türkei", 3), ("Poland", 2), ("Congo", 4)]:
            self.assertEqual(laender.lookup(name, 2025)[0], g, name)

    def test_2024_reversed_changes(self):
        self.assertEqual(laender.lookup("Spain", 2024)[0], 2)
        self.assertEqual(laender.lookup("Romania", 2024)[0], 3)
        self.assertEqual(laender.lookup("Thailand", 2024)[0], 3)

    def test_errors(self):
        for name, year in [("Atlantis", 2025), ("Korea", 2025), ("Vietnam", 2023), ("", 2025)]:
            with self.assertRaises(ValueError):
                laender.lookup(name, year)

    def test_unterhalt_other_country(self):
        r = calc.unterhalt(2025, country="Thailand", paid=10000)
        self.assertEqual(r["group"], 3)
        self.assertEqual(r["max_per_person"], calc.unterhalt(2025, group=3, paid=10000)["max_per_person"])
        self.assertTrue(any("Country matched" in w for w in r["warnings"]))

    def test_eu_warning(self):
        r = calc.unterhalt(2025, country="Poland", paid=1000)
        self.assertTrue(any("EU" in w for w in r["warnings"]))


if __name__ == "__main__":
    unittest.main()
