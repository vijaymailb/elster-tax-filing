"""Extract structured data from PDFs/images (payslips, invoices, receipts) with the Claude API.

Privacy: files are sent to the Anthropic API. Output is redacted (Steuer-ID, IBAN) before it is written,
and only written under private/extracted/.
"""
import base64
import json
import os
import re
from pathlib import Path

MODEL = os.environ.get("TAXHELPER_MODEL", "claude-sonnet-5-6")
DOC_TYPES = ["lohnsteuerbescheinigung", "invoice", "donation_receipt", "insurance_statement",
             "unterhalt_payment", "other"]
MEDIA = {".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
         ".webp": "image/webp", ".gif": "image/gif"}
# Approximate API limits; larger files fail. Re-scan or compress them first.
MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_PDF_BYTES = 30 * 1024 * 1024

STEUER_ID = re.compile(r"(?<!\d)[1-9]\d{10}(?!\d)")  # a Steuer-ID never starts with 0
IBAN_CANDIDATE = re.compile(r"\b[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]){11,30}\b", re.I)


def _iban_ok(candidate):
    """ISO 13616 mod-97 check, so only real IBANs (any country) are masked."""
    s = re.sub(r"\s", "", candidate).upper()
    if not 15 <= len(s) <= 34:
        return False
    digits = "".join(str(int(c, 36)) for c in s[4:] + s[:4])
    return int(digits) % 97 == 1


def mask_iban(text):
    return IBAN_CANDIDATE.sub(lambda m: "[REDACTED-IBAN]" if _iban_ok(m.group(0)) else m.group(0), text)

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
- lohnsteuerbescheinigung: employer, period_start, period_end, steuerklasse (1-6 or null), brutto_arbeitslohn (Zeile 3), lohnsteuer (Zeile 4), solidaritaetszuschlag (Zeile 5), kirchensteuer (Zeile 6),
  lohnersatzleistungen (Kurzarbeitergeld, Elterngeld or similar wage-replacement amounts used for Progressionsvorbehalt; null if none shown),
  an_anteil_rentenversicherung, an_anteil_krankenversicherung, an_anteil_pflegeversicherung, an_anteil_arbeitslosenversicherung (employee shares of social insurance, copy by label, not by line number)
- invoice: vendor, date, description (the items bought, short), total_gross, labour_cost (only if shown separately), category (handwerker | household_service | work_equipment | training | other), paid_by_bank_transfer (true/false/null).
  category work_equipment only for items typically used for work (computer, monitor, keyboard, storage drive, office chair, desk, specialist books); household goods (laundry, kitchen, heating, decoration, general furniture) are other. The user confirms work use later.
- donation_receipt: recipient, date, amount
- insurance_statement: provider, insurance_type, annual_contribution
- unterhalt_payment (bank transfer proof or statement line for money sent to a relative, e.g. parent abroad): recipient_relationship (mother | father | other), recipient_country, date, amount_eur (amount in EUR; if only a foreign-currency amount is shown use null and put it in notes), paid_by_bank_transfer (true if it is a bank/transfer-service transfer, false if cash, null if unclear), to_recipient_own_account (true/false/null)
- other: description
Call record_document exactly once."""


def redact(obj):
    """Recursively mask Steuer-ID and IBAN patterns in strings."""
    if isinstance(obj, str):
        return mask_iban(STEUER_ID.sub("[REDACTED-ID]", obj))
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
                 "labour_cost", "amount", "annual_contribution", "lohnersatzleistungen", "amount_eur",
                 "an_anteil_rentenversicherung", "an_anteil_krankenversicherung",
                 "an_anteil_pflegeversicherung", "an_anteil_arbeitslosenversicherung") and v is not None:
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
        raise ValueError(f"Unsupported file type: {path.name} (use PDF, JPG, PNG, WEBP or GIF; convert iPhone HEIC to JPG)")
    size = path.stat().st_size
    limit = MAX_PDF_BYTES if ext == ".pdf" else MAX_IMAGE_BYTES
    if size > limit:
        raise ValueError(f"{path.name} is {size // 1024 // 1024} MB; limit is about {limit // 1024 // 1024} MB. Compress or re-scan it.")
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


def extract_inbox(inbox, outdir, client=None, model=MODEL, force=False):
    """Extract every supported file in inbox. Returns a report dict; never stops on a single bad file.

    Files that already have an output JSON are skipped unless force=True (saves API cost on re-runs).
    """
    inbox, outdir = Path(inbox), Path(outdir)
    if not inbox.is_dir():
        raise ValueError(f"Inbox folder not found: {inbox}. Create it and put your documents there.")
    outdir.mkdir(parents=True, exist_ok=True)
    report = {"extracted": [], "already_done": [], "unsupported": [], "failed": []}
    files = [p for p in sorted(inbox.iterdir()) if not p.is_dir() and not p.name.startswith(".")]
    stems = [p.stem for p in files if p.suffix.lower() in MEDIA]
    for p in files:
        if p.suffix.lower() not in MEDIA:
            report["unsupported"].append(p.name)
            continue
        # a.pdf and a.jpg share a stem: keep their outputs apart so neither is silently skipped
        name = p.stem if stems.count(p.stem) == 1 else f"{p.stem}{p.suffix.lower().replace('.', '_')}"
        out = outdir / f"{name}.json"
        if out.exists() and not force:
            report["already_done"].append(p.name)
            continue
        try:
            rec = extract_file(p, client=client, model=model)
        except Exception as err:  # API errors, size limits, unreadable files
            report["failed"].append({"file": p.name, "error": str(err)[:300]})
            continue
        out.write_text(json.dumps(rec, indent=2, ensure_ascii=False), encoding="utf-8")
        report["extracted"].append(rec)
    return report


def format_report(report):
    lines = [f"Extracted: {len(report['extracted'])}, already done (skipped): {len(report['already_done'])}"]
    if report["unsupported"]:
        lines.append("Unsupported (not sent): " + ", ".join(report["unsupported"]))
    for f in report["failed"]:
        lines.append(f"FAILED {f['file']}: {f['error']}")
    return "\n".join(lines)
