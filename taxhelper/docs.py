"""Document values file (private/documents.md): values read once from documents, used by crosscheck and calc vorsorge.

Format, one per line: `- key: number`. Keys (all EUR except steuerklasse):
steuerklasse, gross, lohnsteuer, soli, kirchensteuer, rv_employee, rv_employer, kv_total, kv_employer,
pv_total, pv_employer, alv, commute_benefit (tax-free employer commute benefit, the line next to the
Entfernungspauschale). Lines starting with # or other text are ignored.
"""
import re
from pathlib import Path

from . import consistency

KEYS = ("steuerklasse", "gross", "lohnsteuer", "soli", "kirchensteuer", "rv_employee", "rv_employer",
        "kv_total", "kv_employer", "pv_total", "pv_employer", "alv", "commute_benefit")
LINE = re.compile(r"^\s*[-*]\s*(?P<k>[a-z_]+)\s*:\s*(?P<v>.*)$")


def parse(text):
    out = {}
    for line in text.splitlines():
        m = LINE.match(line)
        if m and m.group("k") in KEYS:
            n = consistency.num(m.group("v"))
            if n is not None:
                out[m.group("k")] = n
    return out


def load(path):
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"{path} not found. Copy templates/documents.template.md to private/documents.md first.")
    return parse(path.read_text(encoding="utf-8"))
