"""Document values file (private/documents.md): values read once from documents, used by crosscheck and calculators.

Format, one per line: `- key: value`. Numeric keys (EUR unless noted):
tax_year (the year the documents are for), steuerklasse, kinderfreibetraege (count printed on the certificate),
gross, lohnsteuer, soli, kirchensteuer, rv_employee, rv_employer, kv_total, kv_employer, pv_total, pv_employer, alv,
commute_benefit (tax-free employer commute benefit, the line next to the Entfernungspauschale).
Text keys: bundesland (two-letter code or name of the state you live in; not personal data).
kv_total / pv_total: the "Arbeitnehmerbeitraege" line for health / care insurance. If you are voluntarily insured
(the employer-subsidy line is filled), that line already holds the total contribution. If you are compulsorily
insured, it holds your own share and kv_employer / pv_employer stay empty.
Several certificates (employers): start each one with `- employer: name`; the EUR amounts are added up. A key that
appears twice within one certificate is an error.
Lines starting with # or other text are ignored.
"""
import difflib
import re
from pathlib import Path

from . import consistency

KEYS = ("tax_year", "steuerklasse", "kinderfreibetraege", "gross", "lohnsteuer", "soli", "kirchensteuer",
        "rv_employee", "rv_employer", "kv_total", "kv_employer", "pv_total", "pv_employer", "alv", "commute_benefit")
TEXT_KEYS = ("bundesland", "employer")
NOT_SUMMED = ("tax_year", "steuerklasse", "kinderfreibetraege")
LINE = re.compile(r"^\s*[-*]\s*(?P<k>[a-z_]+)\s*:\s*(?P<v>.*)$")


def parse(text):
    out, seen, count = {}, set(), 0
    for line in text.splitlines():
        m = LINE.match(line)
        if not m:
            continue
        k, v = m.group("k"), m.group("v").strip()
        if v and k not in KEYS + TEXT_KEYS:
            near = difflib.get_close_matches(k, KEYS + TEXT_KEYS, n=1)
            raise ValueError(f"documents file: unknown line '{k}'." + (f" Did you mean '{near[0]}'?" if near else "")
                             + " See templates/documents.template.md.")
        if k == "employer":
            if v:
                count += 1
                if count > 1:
                    seen = set()
        elif k in TEXT_KEYS and v:
            out[k] = v
        elif k in KEYS:
            if re.match(r"-\s*\d", v):
                raise ValueError(f"{k}: negative value '{v}' in the documents file; enter the amount as printed, without a minus.")
            n = consistency.num(v)
            if n is not None:
                if k in seen:
                    raise ValueError(f"{k} appears twice in the documents file. For several employers start each certificate "
                                     "with '- employer: name'.")
                seen.add(k)
                if k == "tax_year":
                    if out.get(k, int(n)) != int(n):
                        raise ValueError("The documents file mixes certificates from different tax years.")
                    out[k] = int(n)
                elif k in NOT_SUMMED:
                    out.setdefault(k, n)  # the first certificate is the main job
                else:
                    out[k] = round(out.get(k, 0.0) + n, 2)
    if count > 1:
        out["certificates"] = count
    return out


def load(path, year=None):
    """Load the values. With `year`, refuse a file that is for another tax year (see check_year)."""
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"{path} not found. Copy templates/documents.template.md to private/documents.md first.")
    d = parse(path.read_text(encoding="utf-8-sig"))
    if year is not None and d.get("tax_year") and int(d["tax_year"]) != int(year):
        raise ValueError(f"{path} holds values for tax year {d['tax_year']}, not {year}. "
                         "Run `python -m taxhelper new-year` or put the right year's certificate values in the file.")
    return d


def year_warnings(d, year):
    """Warnings for a loaded documents dict used for `year` (mismatch is already an error in load)."""
    if not d.get("tax_year"):
        return [f"The documents file has no tax_year line; make sure its values are from the {year} certificate "
                f"and add '- tax_year: {year}'."]
    return []
