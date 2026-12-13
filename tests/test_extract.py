import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from taxhelper import extract
from taxhelper.aggregate import aggregate


class FakeClient:
    def __init__(self, payload):
        self.payload = payload
        self.messages = SimpleNamespace(create=self._create)
        self.calls = []

    def _create(self, **kw):
        self.calls.append(kw)
        return SimpleNamespace(content=[SimpleNamespace(type="tool_use", input=self.payload)])


class ExtractTests(unittest.TestCase):
    def test_redact(self):
        r = extract.redact({"a": "ID 12345678901 and DE89 3704 0044 0532 0130 00", "n": 5, "l": ["x 99999999999"]})
        self.assertNotIn("12345678901", json.dumps(r))
        self.assertNotIn("0532", json.dumps(r))
        self.assertEqual(r["n"], 5)

    def test_validate_flags_problems(self):
        w = extract.validate({"doc_type": "lohnsteuerbescheinigung", "confidence": 0.5,
                              "fields": {"brutto_arbeitslohn": 100, "lohnsteuer": 500}})
        self.assertTrue(any("Low confidence" in x for x in w))
        self.assertTrue(any("larger than gross" in x for x in w))

    def test_validate_bad_number(self):
        w = extract.validate({"doc_type": "donation_receipt", "confidence": 0.9, "fields": {"amount": "50 EUR"}})
        self.assertTrue(any("non-negative number" in x for x in w))

    def test_extract_file_uses_tool_and_redacts(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "spende.pdf"
            f.write_bytes(b"%PDF-1.4 fake")
            client = FakeClient({"doc_type": "donation_receipt", "confidence": 0.95,
                                 "fields": {"recipient": "Hilfe e.V. 12345678901", "amount": 50.0}})
            rec = extract.extract_file(f, client=client)
            call = client.calls[0]
            self.assertEqual(call["tool_choice"]["name"], "record_document")
            self.assertEqual(call["messages"][0]["content"][0]["type"], "document")
            self.assertNotIn("12345678901", json.dumps(rec))
            self.assertEqual(rec["source_file"], "spende.pdf")

    def test_unsupported_type(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "x.docx"
            f.write_bytes(b"x")
            with self.assertRaises(ValueError):
                extract.extract_file(f, client=FakeClient({}))

    def test_extract_inbox_report_and_resume(self):
        with tempfile.TemporaryDirectory() as d:
            inbox, out = Path(d) / "inbox", Path(d) / "out"
            inbox.mkdir()
            (inbox / "a.pdf").write_bytes(b"%PDF-1.4 fake")
            (inbox / "photo.heic").write_bytes(b"x")
            (inbox / ".DS_Store").write_bytes(b"x")
            client = FakeClient({"doc_type": "donation_receipt", "confidence": 0.9, "fields": {"amount": 10}})
            r1 = extract.extract_inbox(inbox, out, client=client)
            self.assertEqual(len(r1["extracted"]), 1)
            self.assertEqual(r1["unsupported"], ["photo.heic"])
            r2 = extract.extract_inbox(inbox, out, client=client)
            self.assertEqual(r2["already_done"], ["a.pdf"])
            self.assertEqual(len(client.calls), 1)  # second run did not call the API again
            r3 = extract.extract_inbox(inbox, out, client=client, force=True)
            self.assertEqual(len(r3["extracted"]), 1)

    def test_extract_inbox_continues_after_failure(self):
        def boom(**kw):
            raise RuntimeError("API down")
        client = SimpleNamespace(messages=SimpleNamespace(create=boom))
        with tempfile.TemporaryDirectory() as d:
            inbox = Path(d) / "inbox"
            inbox.mkdir()
            (inbox / "a.pdf").write_bytes(b"%PDF")
            (inbox / "b.pdf").write_bytes(b"%PDF")
            r = extract.extract_inbox(inbox, Path(d) / "out", client=client)
            self.assertEqual(len(r["failed"]), 2)
            self.assertIn("API down", extract.format_report(r))

    def test_same_stem_different_extension_not_skipped(self):
        with tempfile.TemporaryDirectory() as d:
            inbox, out = Path(d) / "inbox", Path(d) / "out"
            inbox.mkdir()
            (inbox / "a.pdf").write_bytes(b"%PDF-1.4 fake")
            (inbox / "a.jpg").write_bytes(b"fake")
            client = FakeClient({"doc_type": "donation_receipt", "confidence": 0.9, "fields": {"amount": 10}})
            r = extract.extract_inbox(inbox, out, client=client)
            self.assertEqual(len(r["extracted"]), 2)
            self.assertEqual(len(list(out.glob("*.json"))), 2)

    def test_redact_non_german_iban_and_leading_zero(self):
        r = extract.redact({"a": "GB82 WEST 1234 5698 7654 32", "b": "ref 01234567890"})
        self.assertIn("[REDACTED-IBAN]", r["a"])
        self.assertEqual(r["b"], "ref 01234567890")

    def test_aggregate_skips_duplicate_scan(self):
        with tempfile.TemporaryDirectory() as d:
            rec = {"doc_type": "lohnsteuerbescheinigung", "tax_year": 2025, "warnings": [],
                   "fields": {"brutto_arbeitslohn": 50000, "lohnsteuer": 8000, "solidaritaetszuschlag": 0,
                              "kirchensteuer": 0, "steuerklasse": 1, "lohnersatzleistungen": 1200,
                              "an_anteil_rentenversicherung": 4650}}
            for name in ("a.json", "b.json"):
                (Path(d) / name).write_text(json.dumps(dict(rec, source_file=name)))
            s = aggregate(d)
            self.assertEqual(s["employment"]["brutto"], 50000)
            self.assertEqual(s["employment"]["documents"], 1)
            self.assertEqual(s["employment"]["steuerklassen"], [1])
            self.assertEqual(s["employment"]["an_rv"], 4650)
            msgs = [w for n in s["needs_review"] for w in n["warnings"]]
            self.assertTrue(any("duplicate" in w for w in msgs))
            self.assertTrue(any("Kurzarbeitergeld" in w for w in msgs))

    def test_aggregate_two_employers_are_summed(self):
        with tempfile.TemporaryDirectory() as d:
            for i, (b, l) in enumerate(((30000, 4000), (22000, 3500))):
                rec = {"doc_type": "lohnsteuerbescheinigung", "tax_year": 2025, "warnings": [],
                       "source_file": f"e{i}.json",
                       "fields": {"employer": f"Employer {i}", "brutto_arbeitslohn": b, "lohnsteuer": l,
                                  "solidaritaetszuschlag": 0, "kirchensteuer": 0, "steuerklasse": 1}}
                (Path(d) / f"e{i}.json").write_text(json.dumps(rec))
            s = aggregate(d)
            self.assertEqual(s["employment"]["brutto"], 52000)
            self.assertEqual(s["employment"]["lohnsteuer"], 7500)
            self.assertEqual(s["employment"]["documents"], 2)

    def test_aggregate_unterhalt(self):
        with tempfile.TemporaryDirectory() as d:
            recs = [
                {"doc_type": "unterhalt_payment", "source_file": "a.png", "warnings": [],
                 "fields": {"recipient_relationship": "mother", "amount_eur": 300, "date": "2025-03-01",
                            "paid_by_bank_transfer": True, "to_recipient_own_account": True}},
                {"doc_type": "unterhalt_payment", "source_file": "b.png", "warnings": [],
                 "fields": {"recipient_relationship": "mother", "amount_eur": 300, "date": "2025-04-01",
                            "paid_by_bank_transfer": True, "to_recipient_own_account": True}},
                {"doc_type": "unterhalt_payment", "source_file": "c.png", "warnings": [],
                 "fields": {"recipient_relationship": "father", "amount_eur": 200, "date": "2025-05-01",
                            "paid_by_bank_transfer": False, "to_recipient_own_account": None}},
                {"doc_type": "unterhalt_payment", "source_file": "d.png", "warnings": [],
                 "fields": {"recipient_relationship": "father", "amount_eur": 150, "date": "2025-06-01",
                            "paid_by_bank_transfer": True, "to_recipient_own_account": None}},
            ]
            for i, r in enumerate(recs):
                (Path(d) / f"{i}.json").write_text(json.dumps(r))
            s = aggregate(d)
            u = s["unterhalt"]
            self.assertEqual(u["by_person"]["mother"], {"paid": 600.0, "payments": 2})
            self.assertEqual(u["by_person"]["father"]["paid"], 150.0)
            self.assertEqual(u["excluded_not_bank_transfer"], 200.0)
            msgs = [w for n in s["needs_review"] for w in n["warnings"]]
            self.assertTrue(any("cash" in w for w in msgs))
            self.assertTrue(any("own account" in w for w in msgs))

    def test_missing_inbox(self):
        with self.assertRaises(ValueError):
            extract.extract_inbox("/nonexistent/inbox", "/tmp/out", client=FakeClient({}))

    def test_oversized_image_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "big.jpg"
            f.write_bytes(b"0" * (extract.MAX_IMAGE_BYTES + 1))
            with self.assertRaises(ValueError):
                extract.extract_file(f, client=FakeClient({}))

    def test_aggregate(self):
        with tempfile.TemporaryDirectory() as d:
            recs = [
                {"doc_type": "lohnsteuerbescheinigung", "fields": {"brutto_arbeitslohn": 60000, "lohnsteuer": 10000,
                 "solidaritaetszuschlag": 0, "kirchensteuer": 800}, "warnings": []},
                {"doc_type": "donation_receipt", "fields": {"amount": 50}, "warnings": []},
                {"doc_type": "donation_receipt", "fields": {"amount": 25.5}, "warnings": []},
                {"doc_type": "invoice", "source_file": "a.pdf", "fields": {"category": "handwerker", "labour_cost": 800,
                 "total_gross": 1500, "paid_by_bank_transfer": False}, "warnings": []},
                {"doc_type": "invoice", "fields": {"category": "work_equipment", "total_gross": 999}, "warnings": []},
            ]
            for i, r in enumerate(recs):
                (Path(d) / f"{i}.json").write_text(json.dumps(r))
            s = aggregate(d)
            self.assertEqual(s["employment"]["brutto"], 60000)
            self.assertEqual(s["donations"], 75.5)
            self.assertEqual(s["invoices"]["handwerker_labour"], 800)
            self.assertEqual(s["invoices"]["work_equipment"], 999)
            self.assertTrue(any("Bank transfer" in w for n in s["needs_review"] for w in n["warnings"]))

    def test_aggregate_flags_missing_labour_cost(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "x.json").write_text(json.dumps({"doc_type": "invoice", "source_file": "x.pdf",
                "fields": {"category": "handwerker", "total_gross": 500, "paid_by_bank_transfer": True}}))
            s = aggregate(d)
            self.assertTrue(any("Labour cost not shown" in w for n in s["needs_review"] for w in n["warnings"]))


if __name__ == "__main__":
    unittest.main()
