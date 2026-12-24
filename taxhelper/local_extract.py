"""Read text PDFs on your own computer, without sending anything to an API.

Supports the printout of the electronic Lohnsteuerbescheinigung (values are found by the printed LABEL next to them,
not by line number, because numbering changes between years) and simple shop invoices (date, total, description).
Scans without a text layer return nothing; use `extract` (Claude API) for those after redacting them.
Personal data (name, address, Steuer-ID, birth date) is never read into the output.
"""
import re
from pathlib import Path

from . import consistency

CERT_RULES = (  # (key, words that must appear in the row band or the line label, words that must not)
    ("gross", ("bruttoarbeitslohn",), ()),
    ("soli", ("solidarit",), ()),
    ("kirchensteuer", ("kirchensteuer",), ()),
    ("lohnsteuer", ("lohnsteuer", "einbehaltene"), ("kirchen", "solidarit")),
    ("commute_benefit", ("entfernungspauschale",), ()),
    ("rv_employer", ("renten", "arbeitgeber"), ("arbeitnehmer",)),
    ("rv_employee", ("renten", "arbeitnehmer"), ()),
    ("kv_total", ("arbeitnehmerbeitr", "kranken"), ()),
    ("pv_total", ("arbeitnehmerbeitr", "pflege"), ()),
    ("kv_employer", ("steuerfreie", "kranken", "gesetzlich"), ("arbeitnehmerbeitr", "privat")),
    ("pv_employer", ("steuerfreie", "pflege", "gesetzlich"), ("arbeitnehmerbeitr",)),
    ("alv", ("arbeitslosen",), ()),
    ("lohnersatz", ("progressionsvorbehalt",), ("kurzarbeitergeld in",)),
)
LINE_LABEL = re.compile(r"^(\d{1,2})[a-z]?\.")
AMOUNT = re.compile(r"^-?[\d.]+(,\d{2})?$")
REDACT = re.compile(r"(?<!\d)\d{11}(?!\d)")


def _words(path):
    try:
        import pdfplumber
    except ImportError as err:
        raise ImportError("pdfplumber is needed for local PDF reading (pip install pdfplumber)") from err
    with pdfplumber.open(str(path)) as pdf:
        words, text = [], []
        for page in pdf.pages:
            words += [{"x0": w["x0"], "top": w["top"], "text": w["text"]} for w in page.extract_words()]
            text.append(page.extract_text() or "")
    return words, "\n".join(text)


def cert_amount(tokens):
    """EUR amount from the certificate's EUR and Ct columns: '12.34556' -> 12345.56, ['1.234', '56'] -> 1234.56,
    '1.234,56' -> 1234.56."""
    if len(tokens) == 2 and re.fullmatch(r"\d{2}", tokens[1]):
        return float(tokens[0].replace(".", "") + "." + tokens[1])
    t = tokens[0]
    if "," in t:
        return consistency.num(t)
    digits = t.replace(".", "")
    if not digits.lstrip("-").isdigit() or len(digits.lstrip("-")) < 3:
        return None
    return float(digits[:-2] + "." + digits[-2:])


def parse_certificate(words, page_width=595):
    """words: list of {x0, top, text}. Returns (values, unrecognised, info)."""
    split = page_width * 0.49           # right half holds the numbered table
    value_x = page_width * 0.75          # amounts sit in the last columns
    labels = [w for w in words if split <= w["x0"] < split + 15 and LINE_LABEL.match(w["text"])]
    end = min((w["top"] for w in words if w["x0"] >= split and w["text"].startswith("Finanzamt")), default=1e9)
    amounts = [w for w in words if w["x0"] >= value_x and AMOUNT.match(w["text"]) and 90 < w["top"] < end - 2]
    rows = {}
    for w in sorted(amounts, key=lambda w: (round(w["top"]), w["x0"])):
        rows.setdefault(round(w["top"]), []).append(w)
    values, unknown = {}, []
    for top, toks in sorted(rows.items()):
        amount = cert_amount([t["text"] for t in toks])
        if amount is None:
            continue
        above = [l for l in labels if top - 45 <= l["top"] <= top + 8]
        label = max(above, key=lambda l: l["top"])["text"] if above else ""
        band = " ".join(w["text"] for w in words if split <= w["x0"] < value_x and abs(w["top"] - top) <= 8)
        hay = (label + " " + band).lower()
        for key, need, avoid in CERT_RULES:
            if all(n in hay for n in need) and not any(a in hay for a in avoid):
                values[key] = round(values.get(key, 0.0) + amount, 2) if key == "kirchensteuer" else amount
                break
        else:
            unknown.append(f"{label or '?'} {band[:60]}: {amount:,.2f}")
    info = {}
    full = " ".join(w["text"] for w in words)
    m = re.search(r"Lohnsteuerbescheinigung\s+f\S*\s+(20\d\d)", full)
    if m:
        info["tax_year"] = int(m.group(1))
    left = [w for w in words if w["x0"] < split]
    for key, pat, rx in (("steuerklasse", "Steuerklasse", r"^[1-6]$"), ("kinderfreibetraege", "Kinderfreibetr", r"^\d+,\d$")):
        lab = next((w for w in left if pat in w["text"]), None)
        if lab:
            val = next((w for w in sorted(left, key=lambda w: w["top"])
                        if 0 < w["top"] - lab["top"] <= 15 and re.match(rx, w["text"])), None)
            if val:
                info[key] = consistency.num(val["text"])
    return values, unknown, info


HOUSEHOLD = ("wäsche", "waesche", "laundry", "küche", "kueche", "kitchen", "heizlüfter", "heizlufter", "heater",
             "deko", "kissen", "vorhang", "staubsauger", "geschirr", "bettwäsche", "spielzeug", "toy")
WORK = ("ssd", "festplatte", "monitor", "bildschirm", "tastatur", "keyboard", "maus", "mouse", "laptop", "notebook",
        "headset", "webcam", "drucker", "printer", "schreibtisch", "desk", "bürostuhl", "office chair", "docking",
        "usb", "fachbuch", "router")
MONTHS = {"januar": 1, "februar": 2, "märz": 3, "maerz": 3, "april": 4, "mai": 5, "juni": 6, "juli": 7, "august": 8,
          "september": 9, "oktober": 10, "november": 11, "dezember": 12}


def _date(text):
    m = re.search(r"(?:Rechnungsdatum|Lieferdatum|Datum)\D{0,20}?(\d{1,2})\.?\s*([A-Za-zäÄ]+|\d{1,2})\.?\s*(20\d\d)", text)
    if not m:
        m = re.search(r"(\d{1,2})\.(\d{1,2})\.(20\d\d)", text)
    if not m:
        return None
    d, mo, y = m.groups()
    mo = int(mo) if mo.isdigit() else MONTHS.get(mo.lower())
    return f"{y}-{int(mo):02d}-{int(d):02d}" if mo else None


ROW = re.compile(r"^(?P<d>.+?)\s+(?P<q>\d+)\s+-?\d[\d.]*,\d{2}\s*€.*?(?P<g>-?\d[\d.]*,\d{2})\s*€\s*$")


def _kind(text):
    low = text.lower()
    if any(h in low for h in HOUSEHOLD):
        return "household"
    return "possible work equipment" if any(re.search(rf"\b{re.escape(w)}\b", low) for w in WORK) else "unclear"


def _clean(text):
    from . import pii
    text = pii.mask(text, pii.find_steuer_ids(text), "[ID]")
    return pii.mask(REDACT.sub("[ID]", text), pii.find_ibans(REDACT.sub("[ID]", text)), "[IBAN]")[:90]


def parse_invoice(text):
    """Date, total and, when the invoice has a table with a price per line, every item with its own amount."""
    total = None
    for label in ("Zahlbetrag", "Gesamtpreis", "Rechnungsbetrag", "Gesamtbetrag", "Endbetrag", "Summe", "Total"):
        m = re.search(label + r"\D{0,15}?(-?\d[\d.]*,\d{2})", text)
        if m:
            total = consistency.num(m.group(1))
            break
    desc, items = None, []
    m = re.search(r"Beschreibung[^\n]*\n(?:\([^\n]*\n)?([^\n]+)", text)
    if m:
        desc = re.split(r"\s+\d+\s+\d[\d.]*,\d{2}\s*€", m.group(1))[0].strip()
        for line in text[m.start():].split("\n")[1:]:
            if re.match(r"\s*(Gesamtpreis|Gesamtbetrag|Rechnungsbetrag|Summe|Total)\b", line):
                break
            row = ROW.match(line.strip())
            if row:
                items.append({"description": _clean(row.group("d")), "gross": consistency.num(row.group("g")),
                              "kind": _kind(row.group("d"))})
    kind = _kind(desc or text)
    if len(items) > 1:
        kind = "several items"
        desc = f"{len(items)} items"
    return {"date": _date(text), "total_gross": total, "description": _clean(desc or ""), "kind": kind,
            "items": items if len(items) > 1 else []}


def scan(paths):
    out = {"certificates": [], "invoices": [], "skipped": []}
    for p in paths:
        p = Path(p)
        try:
            words, text = _words(p)
        except ImportError:
            raise
        except Exception as err:  # damaged or password-protected file: skip it, read the others
            out["skipped"].append(f"{p.name}: cannot be opened ({type(err).__name__}); damaged or password-protected?")
            continue
        if not text.strip():
            out["skipped"].append(f"{p.name}: no text layer (a scan); use `extract` after redacting it")
        elif "Lohnsteuerbescheinigung" in text:
            values, unknown, info = parse_certificate(words)
            out["certificates"].append({"file": p.name, "values": values, "unrecognised": unknown, **info})
        elif re.search(r"Rechnung|Invoice|Quittung", text, re.I):
            out["invoices"].append({"file": p.name, **parse_invoice(text)})
        else:
            out["skipped"].append(f"{p.name}: not recognised as a certificate or invoice")
    return out


def to_markdown(r, year=None):
    L = ["# Read locally from PDFs (generated; nothing was sent anywhere). Verify against the originals.", ""]
    for c in r["certificates"]:
        L += [f"## Lohnsteuerbescheinigung {c.get('tax_year', '?')} ({c['file']})",
              f"- steuerklasse: {int(c['steuerklasse']) if c.get('steuerklasse') else 'not found'}",
              f"- kinderfreibetraege: {c.get('kinderfreibetraege', 'not found')}"]
        L += [f"- {k}: {v:.2f}" for k, v in c["values"].items()]
        L += [f"- not recognised (check by hand): {u}" for u in c["unrecognised"]]
        L.append("")
    if r["invoices"]:
        L += ["## Invoices", "Work equipment counts only with your stated work share; copy a line into "
              "private/inputs.md as `- item: name=...,gross=...,date=...,share=...` after you decide.", ""]
        for i in r["invoices"]:
            flag = "" if not year or not i["date"] or i["date"].startswith(str(year)) else f" (not in {year})"
            L.append(f"- {i['file']}: {i['description'] or '?'} | {i['total_gross']} EUR | {i['date']}{flag} | "
                     f"{i['kind']}")
            for x in i.get("items", []):
                L.append(f"  - {x['description']} | {x['gross']} EUR | {x['kind']}")
            if i.get("items") and i["total_gross"] and abs(sum(x["gross"] for x in i["items"]) - i["total_gross"]) > 0.01:
                L.append("  - The item prices do not add up to the total (discount or shipping): split it by hand.")
        L.append("")
    if r["skipped"]:
        L += ["## Skipped"] + [f"- {s}" for s in r["skipped"]]
    return "\n".join(L) + "\n"


def fill_documents(docs_path, cert, year):
    """Fill empty or missing keys in documents.md from one certificate. Never overwrites a value; returns
    (filled, conflicts)."""
    from . import docs as docmod
    if cert.get("tax_year") and int(cert["tax_year"]) != int(year):
        raise ValueError(f"The certificate is for {cert['tax_year']}, not {year}.")
    path = Path(docs_path)
    existing = docmod.parse(path.read_text(encoding="utf-8-sig")) if path.is_file() else {}
    if existing.get("tax_year") and int(existing["tax_year"]) != int(year):
        raise ValueError(f"{path} is for tax year {existing['tax_year']}; run new-year first.")
    if existing.get("certificates"):
        raise ValueError(f"{path} holds several certificates; add the values by hand under the right '- employer:' line.")
    new = dict(cert["values"])
    new.pop("lohnersatz", None)
    for k in ("steuerklasse", "kinderfreibetraege"):
        if cert.get(k) is not None:
            new[k] = cert[k]
    new["tax_year"] = int(year)
    lines = path.read_text(encoding="utf-8-sig").split("\n") if path.is_file() else ["# Values from my documents"]
    filled, conflicts = [], []
    keyed = {}
    for i, line in enumerate(lines):
        m = docmod.LINE.match(line)
        if m:
            keyed[m.group("k")] = i
    for k, v in new.items():
        if k in existing:
            if abs(float(existing[k]) - float(v)) > 0.005:
                conflicts.append(f"{k}: file has {existing[k]}, PDF shows {v}")
            continue
        text = f"- {k}: {int(v) if k in ('tax_year', 'steuerklasse') else v}"
        if k in keyed:
            lines[keyed[k]] = text
        else:
            lines.append(text)
        filled.append(k)
    path.write_text("\n".join(lines).rstrip("\n") + "\n", encoding="utf-8")
    return filled, conflicts
