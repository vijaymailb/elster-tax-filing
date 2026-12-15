import unittest

from taxhelper import consistency


def doc(**kv):
    base = {"Marital status [x]": "married", "Spouse lives with you in Germany all year [x]": "yes",
            "Permanently separated at any time this year [x]": "no", "Preferred assessment [x]": "joint",
            "Your Steuerklasse [x]": "3", "Spouse employment this year [x]": "none",
            "Church tax applies (religion) [x]": "no", "Bruttoarbeitslohn, gross": "60.000,00",
            "Einbehaltene Lohnsteuer": "5.000", "Einbehaltener Solidaritätszuschlag": "0",
            "Einbehaltene Kirchensteuer": "0", "Number of children [x]": "2", "Kindergeld received [x]": "yes"}
    base.update(kv)
    return "## C\n" + "\n".join(f"- {k}: {v}" for k, v in base.items())


class ConsistencyTests(unittest.TestCase):
    def levels(self, text, docs=None):
        return [(l, m) for l, m in consistency.check(text, docs)]

    def test_num_parsing(self):
        self.assertEqual(consistency.num("60.000,50 EUR"), 60000.5)
        self.assertEqual(consistency.num("1,234.50"), 1234.5)
        self.assertEqual(consistency.num("5,000"), 5000)
        self.assertIsNone(consistency.num("none"))

    def test_clean_file_has_no_conflict(self):
        self.assertFalse([1 for l, _ in self.levels(doc()) if l == "CONFLICT"])

    def test_document_wins_on_mismatch(self):
        f = self.levels(doc(), {"steuerklasse": 1, "gross": 70000})
        self.assertEqual(sum(1 for l, _ in f if l == "CONFLICT"), 2)

    def test_implausible_lohnsteuer(self):
        f = self.levels(doc(**{"Einbehaltene Lohnsteuer": "40.000"}))
        self.assertTrue(any("45%" in m for _, m in f))

    def test_single_with_class_3_and_joint(self):
        f = self.levels(doc(**{"Marital status [x]": "single"}))
        self.assertGreaterEqual(sum(1 for l, _ in f if l == "CONFLICT"), 2)

    def test_both_spouses_class_3_is_conflict(self):
        f = self.levels(doc(**{"Spouse Steuerklasse [x]": "3"}))
        self.assertTrue(any(l == "CONFLICT" and "Both spouses" in m for l, m in f))
        f = self.levels(doc(**{"Spouse Steuerklasse [x]": "5"}))
        self.assertFalse(any("Both spouses" in m for _, m in f))

    def test_church_tax_withheld_but_typed_no(self):
        f = self.levels(doc(**{"Einbehaltene Kirchensteuer": "400"}))
        self.assertTrue(any("church tax" in m.lower() for l, m in f if l == "CONFLICT"))
