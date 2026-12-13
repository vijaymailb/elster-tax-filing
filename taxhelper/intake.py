"""Completeness check for private/my-tax-data.md. Deterministic, no LLM, no network.

Every line of the form `- Question [hint]: answer` must have an answer, `n/a` (does not apply) or `unknown`
(to be found out). Lines left blank are reported as unanswered; `unknown` answers are reported as open.
"""
import re
from pathlib import Path

UNKNOWN = {"unknown", "?", "tbd", "todo", "not sure", "unsure", "dont know", "don't know"}
FIELD = re.compile(r"^\s*[-*]\s+(?P<label>[^:]+?):\s*(?P<value>.*)$")


def parse(text):
    """Return a list of (section, label, value) for every question line."""
    section, out = "(start)", []
    for line in text.splitlines():
        if line.startswith("## "):
            section = line[3:].strip()
            continue
        m = FIELD.match(line)
        if m:
            out.append((section, m.group("label").strip(), m.group("value").strip()))
    return out


TEMPLATE = Path(__file__).resolve().parents[1] / "templates" / "my-tax-data.template.md"


def check(path, template=TEMPLATE):
    """Count only the questions of the template (sections A to L). Extra bullet lines, for example appended notes,
    are ignored; template questions missing from the file are reported as unanswered."""
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"{path} not found. Copy templates/my-tax-data.template.md to private/my-tax-data.md first.")
    items = parse(path.read_text(encoding="utf-8"))
    if not items:
        raise ValueError(f"No question lines found in {path}. Use the format '- Question: answer'.")
    template = Path(template) if template else None
    missing = []
    if template and template.is_file():
        order = [(s, l) for s, l, _ in parse(template.read_text(encoding="utf-8"))]
        have = {}
        for s, l, v in items:
            have.setdefault(l, v)
        missing = [(s, l) for s, l in order if l not in have]
        items = [(s, l, have[l]) for s, l in order if l in have]
    unanswered = [(s, l) for s, l, v in items if not v] + missing
    unknown = [(s, l) for s, l, v in items if v.strip().lower() in UNKNOWN]
    total = len(items) + len(missing)
    return {"total": total, "answered": total - len(unanswered) - len(unknown),
            "unanswered": unanswered, "unknown": unknown, "missing": missing}


def format_report(r):
    lines = [f"Questions: {r['total']}, answered: {r['answered']}, unanswered: {len(r['unanswered'])}, "
             f"marked unknown: {len(r['unknown'])}"]
    for title, key in (("UNANSWERED (answer, or write n/a if it does not apply)", "unanswered"),
                       ("MARKED UNKNOWN (find out before filing)", "unknown")):
        if r[key]:
            lines.append("")
            lines.append(title)
            last = None
            for section, label in r[key]:
                if section != last:
                    lines.append(f"  {section}")
                    last = section
                lines.append(f"    - {label}")
    if not r["unanswered"]:
        lines.append("")
        lines.append("Intake is complete. Open items above (if any) still need to be resolved.")
    return "\n".join(lines)
