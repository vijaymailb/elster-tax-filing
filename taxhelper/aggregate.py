"""Deterministic roll-up of extracted documents. No LLM involved."""
import json
from pathlib import Path


def _n(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else 0.0


def aggregate(extracted_dir, year=None):
    recs = []
    for p in sorted(Path(extracted_dir).glob("*.json")):
        recs.append(json.loads(p.read_text(encoding="utf-8")))
    if year is not None:
        recs = [r for r in recs if r.get("tax_year") in (None, int(year))]
    s = {"employment": {"brutto": 0.0, "lohnsteuer": 0.0, "soli": 0.0, "kirchensteuer": 0.0, "documents": 0},
         "donations": 0.0, "insurance": 0.0,
         "invoices": {"handwerker_labour": 0.0, "household_service_labour": 0.0,
                      "work_equipment": 0.0, "training": 0.0, "other": 0.0},
         "needs_review": []}
    for r in recs:
        f, t = r.get("fields") or {}, r.get("doc_type")
        if r.get("warnings"):
            s["needs_review"].append({"file": r.get("source_file"), "warnings": r["warnings"]})
        if t == "lohnsteuerbescheinigung":
            e = s["employment"]
            e["brutto"] += _n(f.get("brutto_arbeitslohn")); e["lohnsteuer"] += _n(f.get("lohnsteuer"))
            e["soli"] += _n(f.get("solidaritaetszuschlag")); e["kirchensteuer"] += _n(f.get("kirchensteuer"))
            e["documents"] += 1
        elif t == "donation_receipt":
            s["donations"] += _n(f.get("amount"))
            if f.get("amount") is None:
                s["needs_review"].append({"file": r.get("source_file"), "warnings": ["Donation amount not found."]})
        elif t == "insurance_statement":
            s["insurance"] += _n(f.get("annual_contribution"))
        elif t == "invoice":
            cat = f.get("category")
            if cat == "handwerker":
                s["invoices"]["handwerker_labour"] += _n(f.get("labour_cost"))
            elif cat == "household_service":
                s["invoices"]["household_service_labour"] += _n(f.get("labour_cost"))
            elif cat in ("work_equipment", "training"):
                s["invoices"][cat] += _n(f.get("total_gross"))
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
             f"- Donations: {s['donations']:.2f} EUR", f"- Insurance contributions: {s['insurance']:.2f} EUR",
             f"- Craftsman labour: {i['handwerker_labour']:.2f}, household service labour: {i['household_service_labour']:.2f}",
             f"- Work equipment: {i['work_equipment']:.2f}, training: {i['training']:.2f}, other invoices: {i['other']:.2f}", ""]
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
