"""One-step estimate: reads private/inputs.md, private/documents.md and private/my-tax-data.md, runs every
calculator in order and writes private/YEAR-summary.md. Deterministic; nothing is guessed: missing inputs are listed
as open items and the matching part is left out.
"""
import re
from pathlib import Path

from . import calc, consistency, deadlines, docs as docmod, intake, workdays
from .figures import Figures

LINE = re.compile(r"^\s*[-*]\s*(?P<k>[a-z_]+)\s*:\s*(?P<v>.*)$")
NUMERIC = ("tax_year", "earners", "spouse_gross", "spouse_lohnsteuer", "children", "kindergeld_months", "church_rate",
           "office_days", "vacation_days", "sick_days", "home_office_days", "km_one_way", "filing_costs",
           "account_fees", "other_werbungskosten", "borderline_werbungskosten", "sonderausgaben", "kap_interest",
           "kap_withheld", "kap_allowance_used")
FLAGS = ("joint", "uses_car", "private_kv")
TEXT = ("bundesland",)


def _value(raw):
    v = raw.strip()
    if not v or v.startswith("("):
        return ""
    return re.sub(r"\s+\([^()]*\)\s*$", "", v).strip()  # drop a trailing "(note)" only


def parse_inputs(text):
    out, items = {}, []
    for line in text.splitlines():
        m = LINE.match(line)
        if not m:
            continue
        k, v = m.group("k"), _value(m.group("v"))
        if not v:
            continue
        if k == "item":
            items.append(v)
        elif k in NUMERIC:
            n = consistency.num(v)
            if n is not None:
                out[k] = int(n) if k in ("tax_year", "earners", "children", "kindergeld_months") else n
        elif k in FLAGS:
            out[k] = v.lower().startswith(("y", "ja", "true"))
        elif k in TEXT:
            out[k] = v
    out["items"] = items
    return out


def load_inputs(path, year):
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"{path} not found. Copy templates/inputs.template.md to private/inputs.md and fill it in.")
    d = parse_inputs(path.read_text(encoding="utf-8"))
    if d.get("tax_year") and int(d["tax_year"]) != int(year):
        raise ValueError(f"{path} is for tax year {d['tax_year']}, not {year}.")
    return d


def compute(year, private_dir):
    """Run every calculator. Returns a dict with sections, open items and warnings (no file is written)."""
    from .cli import _parse_item
    private_dir = Path(private_dir)
    inp = load_inputs(private_dir / "inputs.md", year)
    dv = docmod.load(private_dir / "documents.md", year=year)
    out = {"year": int(year), "open_items": [], "warnings": list(docmod.year_warnings(dv, year))}
    opened = out["open_items"]

    def warn(ws):
        for w in ws:
            if w not in out["warnings"]:
                out["warnings"].append(w)

    joint = inp.get("joint", False)
    earners = inp.get("earners", 2 if joint and inp.get("spouse_gross") else 1)
    gross = dv.get("gross")
    if gross is None:
        raise ValueError("private/documents.md has no 'gross' value; enter the Lohnsteuerbescheinigung first.")
    gross_all = gross + inp.get("spouse_gross", 0.0)
    withheld = dv.get("lohnsteuer", 0.0) + inp.get("spouse_lohnsteuer", 0.0)
    if joint and earners > 1 and "spouse_gross" not in inp:
        opened.append("Two earners but no spouse_gross / spouse_lohnsteuer in inputs.md.")

    # --- days ---
    office = inp.get("office_days")
    home = inp.get("home_office_days")
    days = None
    if home is None and office is not None:
        need = [k for k in ("bundesland", "vacation_days", "sick_days") if k not in inp]
        if need:
            opened.append("Home-office days not computed: missing " + ", ".join(need) + " in inputs.md.")
        else:
            days = workdays.commute_days(year, inp["bundesland"], vacation_days=int(inp["vacation_days"]),
                                         sick_days=int(inp["sick_days"]), office_days=int(office))
            home = days["home_office_days_estimate"]
            warn(days["warnings"])
    if office is None:
        opened.append("office_days missing in inputs.md: commute not computed.")

    # --- Werbungskosten ---
    wk = {}
    if office is not None and inp.get("km_one_way") is not None:
        c = calc.commute(year, inp["km_one_way"], int(office), uses_car=inp.get("uses_car", True),
                         employer_benefit=dv.get("commute_benefit", 0.0))
        wk["commute"] = c
        warn(c["warnings"])
        if "uses_car" not in inp:
            opened.append("uses_car not stated: the 4,500 EUR cap without a car was not applied.")
    elif office is not None:
        opened.append("km_one_way missing in inputs.md: commute not computed.")
    if home is not None:
        h = calc.homeoffice(year, int(home))
        h["days"] = int(home)
        wk["homeoffice"] = h
        warn(h["warnings"])
    filing = inp.get("filing_costs", 0.0)
    fig = Figures(year)
    limit = fig.get("steuerberatung_simplified_limit")
    filing_counted = min(filing, limit)
    if filing:
        warn(fig.warnings())
    if filing > limit:
        warn([f"Filing costs above {limit} EUR: only the part for the work-related forms counts; "
              f"{limit} EUR counted, the rest needs a split by the adviser's invoice."])
    eq = calc.equipment(year, [_parse_item(s) for s in inp["items"]]) if inp["items"] else None
    if eq:
        warn(eq["warnings"])
    certain = sum(x["amount"] for x in wk.values()) + filing_counted + inp.get("other_werbungskosten", 0.0)
    borderline = (eq["borderline_total"] if eq else 0.0) + inp.get("account_fees", 0.0) \
        + inp.get("borderline_werbungskosten", 0.0)
    cmp_ = calc.compare_werbungskosten(year, wk.get("commute", {}).get("amount", 0.0),
                                       wk.get("homeoffice", {}).get("amount", 0.0),
                                       filing_counted + inp.get("other_werbungskosten", 0.0))
    warn(cmp_["warnings"])

    # --- Vorsorge ---
    vkeys = ("rv_employee", "rv_employer", "kv_total", "kv_employer", "pv_total", "pv_employer", "alv")
    v = calc.vorsorge(year, employer_subsidy_persons=2 if joint else 1, statutory_kv=not inp.get("private_kv", False),
                      **{k: dv.get(k, 0.0) for k in vkeys})
    warn(v["warnings"])
    if joint and inp.get("spouse_gross"):
        opened.append("Spouse insurance contributions are not in documents.md; Vorsorge covers your certificate only.")

    # --- estimate ---
    common = dict(joint=joint, wage_earners=earners, sonderausgaben=inp.get("sonderausgaben", 0.0),
                  vorsorge_deductible=v["total_deductible"], children=inp.get("children", 0),
                  kindergeld_months=inp.get("kindergeld_months", 12 if inp.get("children") else 0),
                  withheld_lohnsteuer=withheld, withheld_soli=dv.get("soli", 0.0),
                  withheld_kirchensteuer=dv.get("kirchensteuer", 0.0), church_rate=inp.get("church_rate", 0.0),
                  kap_interest=inp.get("kap_interest", 0.0), kap_withheld=inp.get("kap_withheld"),
                  kap_allowance_used=inp.get("kap_allowance_used", 0.0))
    est = calc.estimate(year, gross_all, certain_werbungskosten=certain, borderline_werbungskosten=borderline, **common)
    warn(est["warnings"])
    kap_refund = est.get("kap", {}).get("refund_from_declaring", 0.0)
    if inp.get("kap_interest") and inp.get("kap_withheld") is None:
        opened.append("Bank tax withheld on interest is estimated; take it from the bank's Steuerbescheinigung.")

    # --- sensitivity: +-10 office days (home-office days move the other way when they were computed) ---
    sens = []
    if office is not None and "commute" in wk:
        for delta in (-10, 10):
            o = max(0, int(office) + delta)
            c2 = calc.commute(year, inp["km_one_way"], o, uses_car=inp.get("uses_car", True),
                              employer_benefit=dv.get("commute_benefit", 0.0))["amount"]
            h2 = wk.get("homeoffice", {}).get("amount", 0.0)
            if days is not None:
                h2 = calc.homeoffice(year, max(0, int(home) - delta))["amount"]
            cert2 = c2 + h2 + filing_counted + inp.get("other_werbungskosten", 0.0)
            e2 = calc.estimate(year, gross_all, certain_werbungskosten=cert2, borderline_werbungskosten=borderline,
                               **common)
            sens.append({"office_days": o, "refund_range": e2["refund_range"]})

    out.update({
        "inputs": inp, "documents": {k: v_ for k, v_ in dv.items()},
        "werbungskosten": {"commute": wk.get("commute"), "homeoffice": wk.get("homeoffice"),
                           "filing_costs": filing_counted, "other_certain": inp.get("other_werbungskosten", 0.0),
                           "equipment": eq, "account_fees": inp.get("account_fees", 0.0),
                           "other_borderline": inp.get("borderline_werbungskosten", 0.0),
                           "certain_total": round(certain, 2), "borderline_total": round(borderline, 2),
                           "pauschbetrag": cmp_["pauschbetrag"], "itemise": cmp_["itemise"]},
        "vorsorge": v, "estimate": est, "kap_refund": kap_refund,
        "total_range": [round(est["refund_range"][0] + kap_refund, 2), round(est["refund_range"][1] + kap_refund, 2)],
        "sensitivity": sens,
    })
    klasse = dv.get("steuerklasse")
    try:
        out["deadline"] = deadlines.status(year, mandatory=klasse in (3, 5) or None,
                                           state=inp.get("bundesland"))
    except KeyError as err:
        opened.append(str(err))
    tax_file = private_dir / "my-tax-data.md"
    if tax_file.is_file():
        out["crosscheck"] = consistency.check(tax_file.read_text(encoding="utf-8"), dv)
        r = intake.check(tax_file)
        if r["unanswered"] or r["to_confirm"] or r["unknown"]:
            opened.append(f"Intake: {len(r['unanswered'])} unanswered, {len(r['to_confirm'])} to confirm, "
                          f"{len(r['unknown'])} unknown (python -m taxhelper intake-check).")
    else:
        opened.append("private/my-tax-data.md not found: run the intake.")
    return out


def _eur(x):
    return f"{x:,.2f} EUR"


def to_markdown(s):
    w = s["werbungskosten"]
    est = s["estimate"]
    L = [f"# Tax year {s['year']} - estimate (generated by `python -m taxhelper summary`, do not edit)", "",
         "Estimate only. ELSTER's calculation and the Finanzamt decide. Every figure below comes from the calculators.",
         "", "## Werbungskosten", "| Item | Amount | Basis |", "|---|---|---|"]
    if w["homeoffice"]:
        L.append(f"| Home office | {_eur(w['homeoffice']['amount'])} | {w['homeoffice']['days']} days, "
                 f"{w['homeoffice']['days_counted']} counted |")
    if w["commute"]:
        c = w["commute"]
        L.append(f"| Commute | {_eur(c['amount'])} | {c['days']} days x {c['km_counted']} km = "
                 f"{_eur(c['flat_rate_before_benefit'])} minus employer benefit {_eur(c['employer_benefit'])} |")
    if w["filing_costs"]:
        L.append(f"| Tax filing costs | {_eur(w['filing_costs'])} | paid in {s['year']} |")
    if w["other_certain"]:
        L.append(f"| Other work costs | {_eur(w['other_certain'])} | inputs.md |")
    L.append(f"| **Certain total** | **{_eur(w['certain_total'])}** | Pauschbetrag {w['pauschbetrag']:,} EUR; "
             f"{'itemise' if w['itemise'] else 'Pauschbetrag is higher'} |")
    if w["equipment"]:
        for it in w["equipment"]["items"]:
            L.append(f"| Equipment: {it['name']} (borderline) | {_eur(it['deductible'])} | {it['method']} |")
    if w["account_fees"]:
        L.append(f"| Account fees (borderline) | {_eur(w['account_fees'])} | flat amount, administrative practice |")
    if w["other_borderline"]:
        L.append(f"| Other borderline | {_eur(w['other_borderline'])} | inputs.md |")
    L += ["", "## Other deductions",
          f"- Vorsorge deductible: {_eur(s['vorsorge']['total_deductible'])}",
          f"- Children: {est['certain_only'].get('guenstigerpruefung') or 'none'} is better (Finanzamt checks)",
          "", "## Result",
          f"- Taxable income (zvE), certain only: {est['certain_only']['zve']:,} EUR; income tax "
          f"{est['certain_only']['income_tax']:,} EUR",
          f"- Wage part: {_eur(est['refund_range'][0])} to {_eur(est['refund_range'][1])} "
          "(positive = refund, negative = additional payment)"]
    if s["kap_refund"]:
        L.append(f"- Anlage KAP (bank tax back): about {_eur(s['kap_refund'])}")
    L.append(f"- **Total: about {_eur(s['total_range'][0])} to {_eur(s['total_range'][1])}**")
    if est.get("refund_per_100_eur") is not None:
        L.append(f"- Each extra 100 EUR of deductions changes the result by about {_eur(est['refund_per_100_eur'])}")
    for x in s["sensitivity"]:
        L.append(f"- With {x['office_days']} office days: wage part {_eur(x['refund_range'][0])} to "
                 f"{_eur(x['refund_range'][1])}")
    if s.get("deadline"):
        d = s["deadline"]
        a = d.get("applicable") or d.get("regular")
        if a:
            L.append(f"- Deadline ({d.get('applies', 'regular')}): {a['effective']} ({a['days_left']} days left)")
    if s.get("crosscheck"):
        L += ["", "## Crosscheck"] + [f"- {lvl}: {msg}" for lvl, msg in s["crosscheck"]]
    L += ["", "## Open items"] + ([f"- {o}" for o in s["open_items"]] or ["- none found by the tools"])
    L += ["", "## Warnings"] + [f"- {x}" for x in s["warnings"]]
    return "\n".join(L) + "\n"


def write(year, private_dir):
    s = compute(year, private_dir)
    path = Path(private_dir) / f"{int(year)}-summary.md"
    path.write_text(to_markdown(s), encoding="utf-8")
    return s, path
