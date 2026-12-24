"""Deterministic roll-up of extracted documents. No LLM involved."""
import json
import re
from pathlib import Path


def _n(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else 0.0


def aggregate(extracted_dir, year=None):
    recs, notes = [], []
    for p in sorted(Path(extracted_dir).glob("*.json")):
        try:
            r = json.loads(p.read_text(encoding="utf-8-sig"))
        except ValueError:  # damaged JSON or wrong encoding
            r = None
        if not isinstance(r, dict):
            notes.append({"file": p.name, "warnings": [
                "This results file is damaged and was skipped. Delete it and run `extract` again."]})
            continue
        if year is not None and r.get("tax_year") not in (None, int(year)):
            notes.append({"file": r.get("source_file") or p.name, "warnings": [
                f"Read as a document for tax year {r['tax_year']}, not {year}: not counted. If that is wrong, correct "
                f"tax_year in private/extracted/{p.name}."]})
            continue
        recs.append(r)
    s = {"employment": {"brutto": 0.0, "lohnsteuer": 0.0, "soli": 0.0, "kirchensteuer": 0.0, "documents": 0,
                        "lohnersatz": 0.0, "an_rv": 0.0, "an_kv": 0.0, "an_pv": 0.0, "an_av": 0.0,
                        "steuerklassen": []},
         "donations": 0.0, "insurance": 0.0,
         "unterhalt": {"by_person": {}, "excluded_not_bank_transfer": 0.0},
         "invoices": {"handwerker_labour": 0.0, "household_service_labour": 0.0,
                      "work_equipment": 0.0, "training": 0.0, "other": 0.0},
         "needs_review": notes}
    seen = {}
    for r in recs:
        f, t = r.get("fields") or {}, r.get("doc_type")
        if r.get("warnings"):
            s["needs_review"].append({"file": r.get("source_file"), "warnings": r["warnings"]})
        # The same document scanned twice would be counted twice: skip exact content duplicates.
        key = json.dumps([t, r.get("tax_year"), f], sort_keys=True, default=str)
        if t != "other" and key in seen:
            s["needs_review"].append({"file": r.get("source_file"), "warnings": [
                f"Looks like a duplicate of {seen[key]}; not counted twice. "
                "If it is a genuinely separate document, check the originals."]})
            continue
        seen[key] = r.get("source_file")
        # Payments count in the year they were made: a document dated in another year is flagged, not summed.
        d = f.get("date")
        if year is not None and t in ("invoice", "donation_receipt", "unterhalt_payment") \
                and isinstance(d, str) and re.match(r"^\d{4}-", d) and int(d[:4]) != int(year):
            s["needs_review"].append({"file": r.get("source_file"), "warnings": [
                f"Dated {d}, not in tax year {year}. Deductions count in the year of payment; not counted here. "
                "If it was paid in this year, correct the date in the extracted JSON."]})
            continue
        payment = t in ("invoice", "donation_receipt", "unterhalt_payment")
        dated = isinstance(d, str) and re.match(r"^\d{4}-", d)
        if year is not None and r.get("tax_year") is None and t in (
                "lohnsteuerbescheinigung", "insurance_statement", "invoice", "donation_receipt", "unterhalt_payment") \
                and not (payment and dated):
            s["needs_review"].append({"file": r.get("source_file"), "warnings": [
                f"No date or tax year found; counted for {year}. Check the original and remove it if it belongs to another year."]})
        if t == "lohnsteuerbescheinigung":
            e = s["employment"]
            e["brutto"] += _n(f.get("brutto_arbeitslohn")); e["lohnsteuer"] += _n(f.get("lohnsteuer"))
            e["soli"] += _n(f.get("solidaritaetszuschlag")); e["kirchensteuer"] += _n(f.get("kirchensteuer"))
            e["lohnersatz"] += _n(f.get("lohnersatzleistungen"))
            e["an_rv"] += _n(f.get("an_anteil_rentenversicherung")); e["an_kv"] += _n(f.get("an_anteil_krankenversicherung"))
            e["an_pv"] += _n(f.get("an_anteil_pflegeversicherung")); e["an_av"] += _n(f.get("an_anteil_arbeitslosenversicherung"))
            if f.get("steuerklasse") is not None and f["steuerklasse"] not in e["steuerklassen"]:
                e["steuerklassen"].append(f["steuerklasse"])
            if _n(f.get("lohnersatzleistungen")) > 0:
                s["needs_review"].append({"file": r.get("source_file"), "warnings": [
                    "Wage-replacement benefits (e.g. Kurzarbeitergeld) present: they affect the tax rate "
                    "(Progressionsvorbehalt) and can make filing mandatory. Check with ELSTER/a Lohnsteuerhilfeverein."]})
            e["documents"] += 1
        elif t == "donation_receipt":
            s["donations"] += _n(f.get("amount"))
            if f.get("amount") is None:
                s["needs_review"].append({"file": r.get("source_file"), "warnings": ["Donation amount not found."]})
        elif t == "insurance_statement":
            s["insurance"] += _n(f.get("annual_contribution"))
        elif t == "unterhalt_payment":
            who = f.get("recipient_relationship") or "unknown"
            amt = _n(f.get("amount_eur"))
            if f.get("amount_eur") is None:
                s["needs_review"].append({"file": r.get("source_file"), "warnings": [
                    "Maintenance payment has no EUR amount; enter it by hand (convert foreign amounts using the "
                    "EUR value on your bank statement)."]})
            if f.get("paid_by_bank_transfer") is True and f.get("to_recipient_own_account") is not False:
                p = s["unterhalt"]["by_person"].setdefault(who, {"paid": 0.0, "payments": 0})
                p["paid"] += amt
                p["payments"] += 1
                if f.get("to_recipient_own_account") is None:
                    s["needs_review"].append({"file": r.get("source_file"), "warnings": [
                        "Not confirmed that the money went to the recipient's own account; since 2025 only "
                        "transfers to the recipient's own account count."]})
            else:
                s["unterhalt"]["excluded_not_bank_transfer"] += amt
                s["needs_review"].append({"file": r.get("source_file"), "warnings": [
                    "Maintenance payment is not a confirmed bank transfer to the recipient's own account. Since 2025 cash "
                    "and payments to third parties are not deductible; for earlier years they need strict proof "
                    "(e.g. signed receipts). Not counted here; ask a professional if you rely on them."]})
        elif t == "invoice":
            cat = f.get("category")
            if cat == "handwerker":
                s["invoices"]["handwerker_labour"] += _n(f.get("labour_cost"))
            elif cat == "household_service":
                s["invoices"]["household_service_labour"] += _n(f.get("labour_cost"))
            elif cat in ("work_equipment", "training"):
                s["invoices"][cat] += _n(f.get("total_gross"))
                if cat == "work_equipment":
                    s["needs_review"].append({"file": r.get("source_file"), "warnings": [
                        f"Possible work equipment ({f.get('description') or 'item'}, {_n(f.get('total_gross')):.2f} EUR): "
                        "the category is a guess. Claim it only if you use it for work; give the work share and run "
                        "`calc equipment`."]})
            else:
                s["invoices"]["other"] += _n(f.get("total_gross"))
            if cat in ("handwerker", "household_service") and f.get("labour_cost") is None:
                s["needs_review"].append({"file": r.get("source_file"),
                                         "warnings": ["Labour cost not shown separately; only labour counts. "
                                                      "Ask the provider for an invoice that splits labour and material."]})
            if cat in ("handwerker", "household_service") and f.get("paid_by_bank_transfer") is not True:
                s["needs_review"].append({"file": r.get("source_file"),
                                         "warnings": ["Bank transfer not confirmed; cash payments are not deductible here."]})
    return s


def to_markdown(s):
    e, i = s["employment"], s["invoices"]
    lines = ["# Extracted summary (generated, verify against originals)", "",
             f"- Employment documents: {e['documents']}",
             f"- Brutto: {e['brutto']:.2f} EUR, Lohnsteuer: {e['lohnsteuer']:.2f}, Soli: {e['soli']:.2f}, Kirchensteuer: {e['kirchensteuer']:.2f}",
             f"- Steuerklasse: {', '.join(str(x) for x in e['steuerklassen']) or 'not found'}; wage-replacement benefits: {e['lohnersatz']:.2f} EUR",
             f"- Employee social insurance shares (from Bescheinigung): pension {e['an_rv']:.2f}, health {e['an_kv']:.2f}, care {e['an_pv']:.2f}, unemployment {e['an_av']:.2f}",
             f"- Donations: {s['donations']:.2f} EUR", f"- Insurance contributions: {s['insurance']:.2f} EUR",
             "- Maintenance paid by bank transfer: " + (", ".join(
                 f"{who} {v['paid']:.2f} EUR ({v['payments']} payments)" for who, v in s["unterhalt"]["by_person"].items())
                 or "none") + f"; excluded (not a bank transfer): {s['unterhalt']['excluded_not_bank_transfer']:.2f} EUR",
             f"- Craftsman labour: {i['handwerker_labour']:.2f}, household service labour: {i['household_service_labour']:.2f}",
             f"- Possible work equipment (not counted until you confirm the work use): {i['work_equipment']:.2f}, "
             f"training: {i['training']:.2f}, other invoices: {i['other']:.2f}", ""]
    if s["needs_review"]:
        lines.append("## Needs manual review")
        for n in s["needs_review"]:
            lines.append(f"- {n['file']}: " + "; ".join(n["warnings"]))
    return "\n".join(lines) + "\n"


def write_summary(extracted_dir, out_dir, year=None):
    s = aggregate(extracted_dir, year)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(s, indent=2), encoding="utf-8")
    (out / "extracted-summary.md").write_text(to_markdown(s), encoding="utf-8")
    return s
