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


def check(path):
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"{path} not found. Copy templates/my-tax-data.template.md to private/my-tax-data.md first.")
    items = parse(path.read_text(encoding="utf-8"))
    if not items:
        raise ValueError(f"No question lines found in {path}. Use the format '- Question: answer'.")
    unanswered = [(s, l) for s, l, v in items if not v]
    unknown = [(s, l) for s, l, v in items if v.strip().lower() in UNKNOWN]
    return {"total": len(items), "answered": len(items) - len(unanswered) - len(unknown),
            "unanswered": unanswered, "unknown": unknown}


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
