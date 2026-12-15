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


def _template_questions(template=TEMPLATE):
    return [(s, l) for s, l, _ in parse(Path(template).read_text(encoding="utf-8"))]


def set_answer(path, match, value, section=None):
    """Set the answer of the one question whose label contains `match` (case-insensitive)."""
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"{path} not found.")
    lines = path.read_text(encoding="utf-8").split("\n")
    hits, sec = [], "(start)"
    for i, line in enumerate(lines):
        if line.startswith("## "):
            sec = line[3:].strip()
            continue
        m = FIELD.match(line)
        if m and match.lower() in m.group("label").lower() and (not section or sec.lower().startswith(section.lower())):
            hits.append((i, m.group("label")))
    if not hits:
        raise ValueError(f"No question contains '{match}'.")
    if len(hits) > 1:
        raise ValueError("More than one question matches; use a longer text or --section: " +
                         "; ".join(l for _, l in hits[:5]))
    i, label = hits[0]
    lines[i] = f"- {label}: {value}"
    path.write_text("\n".join(lines), encoding="utf-8")
    return label


def sync(path, template=TEMPLATE):
    """Insert template questions missing from the file (blank answers), keeping order. Returns the labels added."""
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"{path} not found.")
    lines = path.read_text(encoding="utf-8").split("\n")
    have = {l for _, l, _ in parse("\n".join(lines))}
    added, order = [], _template_questions(template)
    for idx, (sec, label) in enumerate(order):
        if label in have:
            continue
        # insert after the nearest previous template question already in the file, else after the section heading
        pos = None
        for j in range(idx - 1, -1, -1):
            if order[j][1] in have:
                pos = next(k for k, ln in enumerate(lines) if (FIELD.match(ln) and FIELD.match(ln).group("label").strip() == order[j][1]))
                break
        if pos is None or order[j][0] != sec:
            pos = next((k for k, ln in enumerate(lines) if ln.startswith("## ") and ln[3:].strip() == sec), len(lines) - 1)
        lines.insert(pos + 1, f"- {label}:")
        have.add(label)
        added.append(label)
    path.write_text("\n".join(lines), encoding="utf-8")
    return added


def new_year(year, private_dir, template=TEMPLATE, force=False):
    """Archive private/my-tax-data.md (named by its tax year) and start a new one from the template."""
    private_dir = Path(private_dir)
    private_dir.mkdir(exist_ok=True)
    target = private_dir / "my-tax-data.md"
    archived = None
    if target.is_file() and target.read_text(encoding="utf-8").strip():
        old_year = next((v for _, l, v in parse(target.read_text(encoding="utf-8")) if l.lower().startswith("tax year")), "")
        import re
        m = re.search(r"(20\d\d)", old_year or "")
        tag = m.group(1) if m else "previous"
        archived = private_dir / f"my-tax-data.{tag}.md"
        n = 1
        while archived.exists():
            if not force:
                n += 1
                archived = private_dir / f"my-tax-data.{tag}-{n}.md"
            else:
                break
        target.replace(archived)
    text = Path(template).read_text(encoding="utf-8")
    out = []
    for line in text.split("\n"):
        m = FIELD.match(line)
        if m and m.group("label").lower().startswith("tax year or years to file") and not m.group("value"):
            line = line.rstrip() + f" {int(year)}"
        out.append(line)
    target.write_text("\n".join(out), encoding="utf-8")
    return str(archived) if archived else None
