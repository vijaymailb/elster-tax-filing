"""Completeness check for private/my-tax-data.md. Deterministic, no LLM, no network.

Every line of the form `- Question [hint]: answer` must have an answer, `n/a` (does not apply) or `unknown`
(to be found out). Lines left blank are reported as unanswered; `unknown` answers are reported as open.
"""
import re
from pathlib import Path

UNKNOWN = {"unknown", "?", "tbd", "todo", "not sure", "unsure", "dont know", "don't know"}
CARRIED = re.compile(r"\(from (?:19|20)\d\d, confirm\)")
# Answers that rarely change between years; `new-year --carry` copies them, marked "(from YEAR, confirm)".
CARRY_LABELS = (
    "date you (and your spouse) became tax resident", "church tax applies", "disability or care grade",
    "elster account", "own or rent your home", "marital status", "date of marriage", "spouse lives with you",
    "spouse religion", "spouse income or assets abroad", "spouse health insurance", "health insurance [",
    "care insurance [", "kind of account your salary", "commute one-way kilometres", "commute transport",
    "each child's birth date", "other parent and arrangement", "any child living abroad",
)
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
    items = parse(path.read_text(encoding="utf-8-sig"))
    if not items:
        raise ValueError(f"No question lines found in {path}. Use the format '- Question: answer'.")
    template = Path(template) if template else None
    missing = []
    if template and template.is_file():
        order = [(s, l) for s, l, _ in parse(template.read_text(encoding="utf-8-sig"))]
        have = {}
        for s, l, v in items:
            have.setdefault(l, v)
        missing = [(s, l) for s, l in order if l not in have]
        items = [(s, l, have[l]) for s, l in order if l in have]
    unanswered = [(s, l) for s, l, v in items if not v] + missing
    unknown = [(s, l) for s, l, v in items if v.strip().lower() in UNKNOWN]
    to_confirm = [(s, l) for s, l, v in items if CARRIED.search(v)]
    total = len(items) + len(missing)
    return {"total": total, "answered": total - len(unanswered) - len(unknown) - len(to_confirm),
            "unanswered": unanswered, "unknown": unknown, "to_confirm": to_confirm, "missing": missing}


def format_report(r):
    lines = [f"Questions: {r['total']}, answered: {r['answered']}, unanswered: {len(r['unanswered'])}, "
             f"to confirm: {len(r.get('to_confirm', []))}, marked unknown: {len(r['unknown'])}"]
    for title, key in (("UNANSWERED (answer, or write n/a if it does not apply)", "unanswered"),
                       ("CARRIED OVER FROM LAST YEAR (confirm or correct, then remove the '(from YEAR, confirm)' note)", "to_confirm"),
                       ("MARKED UNKNOWN (find out before filing)", "unknown")):
        if r.get(key):
            lines.append("")
            lines.append(title)
            last = None
            for section, label in r[key]:
                if section != last:
                    lines.append(f"  {section}")
                    last = section
                lines.append(f"    - {label}")
    if not r["unanswered"] and not r.get("to_confirm"):
        lines.append("")
        lines.append("Intake is complete. Open items above (if any) still need to be resolved.")
    return "\n".join(lines)


def _template_questions(template=TEMPLATE):
    return [(s, l) for s, l, _ in parse(Path(template).read_text(encoding="utf-8-sig"))]


def set_answer(path, match, value, section=None):
    """Set the answer of the one question whose label contains `match` (case-insensitive)."""
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"{path} not found.")
    lines = path.read_text(encoding="utf-8-sig").split("\n")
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
    value = " ".join(str(value).split())  # one line only, so an answer can never add or change other questions
    i, label = hits[0]
    lines[i] = f"- {label}: {value}"
    path.write_text("\n".join(lines), encoding="utf-8")
    return label


BULK_REFUSED = ("A.",)  # scope questions are always answered one by one


def set_section(path, section, value):
    """Answer every UNANSWERED question of one section with `value` (for example 'none' when the user said the whole
    section does not apply). Answered lines are kept. Section A (scope) is refused. Returns the labels set."""
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"{path} not found.")
    if not value.strip():
        raise ValueError("A value is needed, for example 'none (user: whole section does not apply)'.")
    lines = path.read_text(encoding="utf-8-sig").split("\n")
    sec, hits, sections = "(start)", [], set()
    for i, line in enumerate(lines):
        if line.startswith("## "):
            sec = line[3:].strip()
            continue
        if not sec.lower().startswith(section.lower()):
            continue
        sections.add(sec)
        m = FIELD.match(line)
        if m and not m.group("value").strip():
            hits.append((i, m.group("label").strip()))
    if not sections:
        raise ValueError(f"No section starts with '{section}'.")
    if len(sections) > 1:
        raise ValueError("More than one section matches: " + "; ".join(sorted(sections)))
    if next(iter(sections)).startswith(BULK_REFUSED):
        raise ValueError("Scope questions (section A) must be answered one by one.")
    value = " ".join(value.split())
    for i, label in hits:
        lines[i] = f"- {label}: {value}"
    path.write_text("\n".join(lines), encoding="utf-8")
    return [l for _, l in hits]


def sync(path, template=TEMPLATE):
    """Insert template questions missing from the file (blank answers), keeping order. Returns the labels added."""
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"{path} not found.")
    lines = path.read_text(encoding="utf-8-sig").split("\n")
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


def _archive(path, tag):
    dest = path.with_name(f"{path.stem}.{tag}{path.suffix}")
    n = 1
    while dest.exists():
        n += 1
        dest = path.with_name(f"{path.stem}.{tag}-{n}{path.suffix}")
    path.replace(dest)
    return dest


DOCS_TEMPLATE = TEMPLATE.with_name("documents.template.md")


def new_year(year, private_dir, template=TEMPLATE, force=False, carry=False, docs_template=DOCS_TEMPLATE):
    """Archive private/my-tax-data.md, documents.md and inputs.md (named by their tax year) and start new ones.

    carry=True copies answers that rarely change (CARRY_LABELS) into the new file, marked "(from YEAR, confirm)";
    intake-check lists them until the user confirms each one. Returns the archived my-tax-data path or None.
    """
    private_dir = Path(private_dir)
    private_dir.mkdir(exist_ok=True)
    target = private_dir / "my-tax-data.md"
    archived, old_items, tag = None, [], "previous"
    if target.is_file() and target.read_text(encoding="utf-8-sig").strip():
        old_items = parse(target.read_text(encoding="utf-8-sig"))
        old_year = next((v for _, l, v in old_items if l.lower().startswith("tax year")), "")
        m = re.search(r"(20\d\d)", old_year or "")
        tag = m.group(1) if m else "previous"
        if tag == str(year) and not force:
            raise ValueError(f"private/my-tax-data.md is already for {year}. Nothing was changed. Use --force to archive it and start again.")
        archived = _archive(target, tag)
    docs_file = private_dir / "documents.md"
    if docs_file.is_file() and docs_file.read_text(encoding="utf-8-sig").strip():
        from . import docs as docmod
        dtag = docmod.parse(docs_file.read_text(encoding="utf-8-sig")).get("tax_year") or tag
        if str(dtag) != str(year):
            _archive(docs_file, dtag)
    if not docs_file.exists() and Path(docs_template).is_file():
        dt = Path(docs_template).read_text(encoding="utf-8-sig").replace("- tax_year:", f"- tax_year: {int(year)}", 1)
        docs_file.write_text(dt, encoding="utf-8")
    inputs_file, inputs_template = private_dir / "inputs.md", Path(docs_template).with_name("inputs.template.md")
    if inputs_file.is_file() and inputs_file.read_text(encoding="utf-8-sig").strip():
        ym = re.search(r"^\s*[-*]\s*tax_year\s*:\s*(20\d\d)", inputs_file.read_text(encoding="utf-8-sig"), re.M)
        itag = ym.group(1) if ym else tag
        if str(itag) != str(year):
            _archive(inputs_file, itag)
    if not inputs_file.exists() and inputs_template.is_file():
        it = inputs_template.read_text(encoding="utf-8-sig").replace("- tax_year:", f"- tax_year: {int(year)}", 1)
        inputs_file.write_text(it, encoding="utf-8")
    old = {l: v for _, l, v in old_items}
    text = Path(template).read_text(encoding="utf-8-sig")
    out = []
    for line in text.split("\n"):
        m = FIELD.match(line)
        if m and not m.group("value"):
            label = m.group("label").strip()
            if label.lower().startswith("tax year or years to file"):
                line = line.rstrip() + f" {int(year)}"
            elif carry and archived and any(label.lower().startswith(c) for c in CARRY_LABELS):
                prev = CARRIED.sub("", old.get(label, "")).strip()
                if prev and prev.lower() not in UNKNOWN:
                    line = f"- {label}: {prev} (from {tag}, confirm)"
        out.append(line)
    target.write_text("\n".join(out), encoding="utf-8")
    return str(archived) if archived else None
