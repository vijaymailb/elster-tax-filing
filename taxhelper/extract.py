"""Extract structured data from PDFs/images (payslips, invoices, receipts) with the Claude API.

Privacy: files are sent to the Anthropic API. Output is redacted (Steuer-ID, IBAN) before it is written,
and only written under private/extracted/.
"""
import base64
import json
import os
import re
from pathlib import Path

MODEL = os.environ.get("TAXHELPER_MODEL", "claude-sonnet-5-5")
DOC_TYPES = ["lohnsteuerbescheinigung", "invoice", "donation_receipt", "insurance_statement", "other"]
MEDIA = {".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}

STEUER_ID = re.compile(r"(?<!\d)\d{11}(?!\d)")
IBAN = re.compile(r"\bDE\d{2}(?:\s?\d{4}){4}\s?\d{2}\b", re.I)

TOOL = {
    "name": "record_document",
    "description": "Record the structured contents of one tax-relevant document.",
    "input_schema": {
        "type": "object",
        "properties": {
            "doc_type": {"type": "string", "enum": DOC_TYPES},
            "tax_year": {"type": ["integer", "null"]},
            "fields": {"type": "object", "description": "Fields for this doc_type, see instructions. Use null when not visible."},
            "confidence": {"type": "number", "minimum": 0, "maximum": 1},
            "notes": {"type": "string"},
        },
        "required": ["doc_type", "fields", "confidence"],
    },
}

PROMPT = """You extract data from one German tax document for an employee's income tax return.
Rules: copy numbers exactly as printed; never guess or compute missing values; use null when a field is not visible.
Amounts are EUR as plain numbers (1234.56). Dates are YYYY-MM-DD.
Do NOT include Steuer-ID, Steuernummer, IBAN, or addresses in any field.

fields by doc_type:
- lohnsteuerbescheinigung: employer, period_start, period_end, brutto_arbeitslohn (Zeile 3), lohnsteuer (Zeile 4), solidaritaetszuschlag (Zeile 5), kirchensteuer (Zeile 6)
- invoice: vendor, date, total_gross, labour_cost (only if shown separately), category (handwerker | household_service | work_equipment | training | other), paid_by_bank_transfer (true/false/null)
- donation_receipt: recipient, date, amount
- insurance_statement: provider, insurance_type, annual_contribution
- other: description
Call record_document exactly once."""


def redact(obj):
    """Recursively mask Steuer-ID and IBAN patterns in strings."""
    if isinstance(obj, str):
        return IBAN.sub("[REDACTED-IBAN]", STEUER_ID.sub("[REDACTED-ID]", obj))
    if isinstance(obj, list):
        return [redact(x) for x in obj]
    if isinstance(obj, dict):
        return {k: redact(v) for k, v in obj.items()}
    return obj


def validate(rec):
    """Return a list of plausibility warnings. Never raises on bad model output."""
    w = []
    if rec.get("doc_type") not in DOC_TYPES:
        w.append("Unknown doc_type.")
    fields = rec.get("fields") or {}
    if rec.get("confidence", 0) < 0.7:
        w.append("Low confidence: check this document manually.")
    for k, v in fields.items():
        if k in ("brutto_arbeitslohn", "lohnsteuer", "solidaritaetszuschlag", "kirchensteuer", "total_gross",
                 "labour_cost", "amount", "annual_contribution") and v is not None:
            if not isinstance(v, (int, float)) or isinstance(v, bool) or v < 0:
                w.append(f"Field '{k}' is not a non-negative number: {v!r}")
    if rec.get("doc_type") == "lohnsteuerbescheinigung":
        b, l = fields.get("brutto_arbeitslohn"), fields.get("lohnsteuer")
        if b is None or l is None:
            w.append("Lohnsteuerbescheinigung missing brutto_arbeitslohn or lohnsteuer.")
        elif isinstance(b, (int, float)) and isinstance(l, (int, float)) and l > b:
            w.append("Lohnsteuer is larger than gross wage; likely misread.")
    if rec.get("doc_type") == "invoice":
        t, lc = fields.get("total_gross"), fields.get("labour_cost")
        if isinstance(t, (int, float)) and isinstance(lc, (int, float)) and lc > t:
            w.append("labour_cost exceeds total_gross.")
    return w


def _block(path):
    ext = path.suffix.lower()
    if ext not in MEDIA:
        raise ValueError(f"Unsupported file type: {path.name}")
    data = base64.standard_b64encode(path.read_bytes()).decode()
    kind = "document" if ext == ".pdf" else "image"
    return {"type": kind, "source": {"type": "base64", "media_type": MEDIA[ext], "data": data}}


def extract_file(path, client=None, model=MODEL):
    path = Path(path)
    if client is None:
        import anthropic  # lazy: tests and calculators do not need the SDK
        client = anthropic.Anthropic()
    resp = client.messages.create(
        model=model,
        max_tokens=2000,
        tools=[TOOL],
        tool_choice={"type": "tool", "name": "record_document"},
        messages=[{"role": "user", "content": [_block(path), {"type": "text", "text": PROMPT}]}],
    )
    rec = next((b.input for b in resp.content if getattr(b, "type", "") == "tool_use"), None)
    if rec is None:
        rec = {"doc_type": "other", "fields": {"description": "extraction failed"}, "confidence": 0.0}
    rec = redact(dict(rec))
    rec["source_file"] = path.name
    rec["warnings"] = validate(rec)
    return rec


def extract_inbox(inbox, outdir, client=None, model=MODEL):
    inbox, outdir = Path(inbox), Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    results = []
    for p in sorted(inbox.iterdir()):
        if p.suffix.lower() not in MEDIA:
            continue
        rec = extract_file(p, client=client, model=model)
        (outdir / f"{p.stem}.json").write_text(json.dumps(rec, indent=2, ensure_ascii=False), encoding="utf-8")
        results.append(rec)
    return results
