"""One-step estimate: reads private/inputs.md, private/documents.md and private/my-tax-data.md, runs every
calculator in order and writes private/YEAR-summary.md. Deterministic; nothing is guessed: missing inputs are listed
as open items and the matching part is left out.
"""
import re
from pathlib import Path

from . import calc, consistency, deadlines, docs as docmod, filing as filing_mod, intake, workdays
from .figures import Figures

LINE = re.compile(r"^\s*[-*]\s*(?P<k>[a-z_]+)\s*:\s*(?P<v>.*)$")
NUMERIC = ("tax_year", "earners", "spouse_gross", "spouse_lohnsteuer", "spouse_soli",
           "spouse_kirchensteuer", "spouse_werbungskosten", "spouse_vorsorge", "children", "kindergeld_months", "church_rate",
           "office_days", "vacation_days", "sick_days", "home_office_days", "km_one_way", "filing_costs",
           "account_fees", "other_werbungskosten", "borderline_werbungskosten", "sonderausgaben", "kap_interest",
           "kap_withheld", "kap_allowance_used",
           "household_services", "craftsman_labour", "child_share", "wage_replacement",
           "single_parent_months", "medical_costs", "union_fees", "spouse_union_fees", "alimony_received",
           "household_minijob")
WHOLE = ("tax_year", "earners", "children", "kindergeld_months", "office_days", "vacation_days", "sick_days",
         "home_office_days")
SPOUSE = ("spouse_gross", "spouse_lohnsteuer", "spouse_soli", "spouse_kirchensteuer", "spouse_werbungskosten",
          "spouse_vorsorge")
# repeated lines "key: name=...,field=..." -> (allowed fields, required fields)
RECORDS = {
    "support": (("name", "country", "group", "paid", "own_income", "kv_pv", "other_supporters", "months"), ("paid",)),
    "child_away": (("name", "months", "share"), ("name",)),
    "childcare": (("name", "costs"), ("costs",)),
    "school_fees": (("name", "costs"), ("costs",)),
    "disability": (("name", "degree", "helpless", "share", "travel"), ()),
    "care": (("name", "grade", "caregivers"), ("grade",)),
    "second_home": (("name", "months", "rent", "trips", "km", "meal_full_days", "meal_partial_days", "other", "reimbursed",
                     "abroad", "full_rate", "partial_rate"), ("months", "rent")),
    "business_trip": (("name", "km", "own_car", "tickets", "lodging", "full_days", "partial_days", "breakfasts", "mains", "other",
                       "reimbursed", "abroad", "full_rate", "partial_rate"), ()),
    "alimony": (("name", "paid", "insurance"), ("paid",)),
    "training": (("name", "costs"), ("costs",)),
    "pension": (("name", "amount", "start", "allowance", "kv_pv", "owner"), ("amount", "start")),
}
RECORD_TEXT = ("name", "country", "travel", "owner")
RECORD_FLAGS = ("helpless", "abroad", "own_car")
FLAGS = ("joint", "uses_car", "private_kv", "single_parent")
TEXT = ("bundesland",)


def _value(raw):
    v = raw.strip()
    if not v or v.startswith("("):
        return ""
    return re.sub(r"\s+\([^()]*\)\s*$", "", v).strip()  # drop a trailing "(note)" only


def _number(key, v):
    if re.match(r"-\s*\d", v):
        raise ValueError(f"inputs.md: {key} is negative ('{v}'); enter it without a minus.")
    n = consistency.num(v)
    if n is None:
        raise ValueError(f"inputs.md: cannot read a number for {key} from '{v}'. Leave the line empty if it is unknown.")
    if key == "church_rate" and ("%" in v or n >= 1):
        n = round(n / 100, 4)
    if key in WHOLE:
        if n != int(n):
            raise ValueError(f"inputs.md: {key} must be a whole number (got '{v}').")
        n = int(n)
    return n


def _flag(key, v):
    low = v.lower()
    if re.match(r"(yes|y|ja|j|true)\b", low):
        return True
    if re.match(r"(no|n|nein|false|none|n/a)\b", low):
        return False
    raise ValueError(f"inputs.md: {key} must be yes or no (got '{v}').")


def _record(kind, v):
    """One repeated line, for example support: name=Mother,country=India,paid=2400,own_income=0"""
    allowed, required = RECORDS[kind]
    d = {}
    for part in (x.strip() for x in v.split(",") if x.strip()):
        k, eq, val = (x.strip() for x in part.partition("="))
        if k in RECORD_FLAGS and k in allowed and k not in d:
            d[k] = _flag(k, val) if eq else True
            continue
        if not eq or k not in allowed or k in d:
            raise ValueError(f"inputs.md: cannot read '{part}' in the {kind} line. Allowed: {', '.join(allowed)}.")
        d[k] = val if k in RECORD_TEXT else _number(f"{kind} {k}", val)
    if any(r not in d for r in required) or (kind == "support" and not ("country" in d or "group" in d)) \
            or (kind == "disability" and not ("degree" in d or d.get("helpless"))):
        need = {"support": "paid= and country= (or group=)", "disability": "degree= or helpless"}.get(
            kind, " and ".join(f"{r}=" for r in required))
        raise ValueError(f"inputs.md: every {kind} line needs {need}.")
    return d


def parse_inputs(text):
    out = {"items": [], **{k: [] for k in RECORDS}}
    for line in text.splitlines():
        m = LINE.match(line)
        if not m:
            continue
        k, v = m.group("k"), _value(m.group("v"))
        if not v or v.lower() in intake.UNKNOWN:
            continue
        if k == "item":
            out["items"].append(v)
        elif k in RECORDS:
            out[k].append(_record(k, v))
        elif k in NUMERIC:
            out[k] = _number(k, v)
        elif k in FLAGS:
            out[k] = _flag(k, v)
        elif k in TEXT:
            out[k] = v
        else:
            raise ValueError(f"inputs.md: unknown line '{k}'. See templates/inputs.template.md.")
    return out


def load_inputs(path, year):
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"{path} not found. Copy templates/inputs.template.md to private/inputs.md and fill it in.")
    d = parse_inputs(path.read_text(encoding="utf-8-sig"))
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

    # --- facts that change the result a lot are never assumed silently ---
    assumed = []
    if "joint" not in inp:
        assumed.append("joint is empty in inputs.md: calculated as a single person.")
    if "children" not in inp:
        assumed.append("children is empty in inputs.md: calculated without children (enter 0 if there are none).")
    elif inp["children"] and "kindergeld_months" not in inp:
        assumed.append("kindergeld_months is empty in inputs.md: calculated with 12 months.")
    if "church_rate" not in inp:
        assumed.append("church_rate is empty in inputs.md: calculated without church tax (enter 0 if none applies).")
    joint = inp.get("joint", False)
    child_share = 1.0 if joint else inp.get("child_share", 0.5)
    if inp.get("children") and not joint and "child_share" not in inp:
        assumed.append("child_share is empty in inputs.md: calculated with one parent's half of the child allowance and Kindergeld.")
    for key, label in (("lohnsteuer", "the withheld Lohnsteuer"), ("rv_employee", "your pension contributions"),
                       ("kv_total", "your health insurance"), ("pv_total", "your care insurance")):
        if key not in dv:
            assumed.append(f"{key} is missing in documents.md: {label} counted as 0 (enter 0 if that is correct).")
    if inp.get("church_rate") and "kirchensteuer" not in dv:
        assumed.append("kirchensteuer is missing in documents.md: withheld church tax counted as 0.")
    opened += [f"ASSUMED: {a}" for a in assumed]
    if not joint and any(inp.get(k) for k in SPOUSE):
        raise ValueError("inputs.md has spouse amounts but not 'joint: yes'. For separate assessment leave the spouse lines empty.")
    earners = 2 if inp.get("spouse_gross") else 1
    if inp.get("earners", earners) != earners:
        opened.append(f"inputs.md says earners: {inp['earners']}, but spouse_gross is "
                      f"{'given' if earners == 2 else 'empty'}; calculated with {earners}.")
    if earners == 1 and any(inp.get(k) for k in SPOUSE):
        raise ValueError("inputs.md has spouse amounts but no spouse_gross; add it from the spouse's Lohnsteuerbescheinigung.")
    if earners == 2 and "spouse_lohnsteuer" not in inp:
        opened.append("spouse_lohnsteuer is empty: the spouse's withheld tax is not counted, so the refund is too low.")
    gross = dv.get("gross")
    if gross is None:
        raise ValueError("private/documents.md has no 'gross' value; enter the Lohnsteuerbescheinigung first.")
    gross_all = gross + inp.get("spouse_gross", 0.0)
    withheld = dv.get("lohnsteuer", 0.0) + inp.get("spouse_lohnsteuer", 0.0)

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

    entered = [k for k in ("office_days", "home_office_days", "vacation_days", "sick_days") if inp.get(k)]
    total_days, calendar_days = sum(inp[k] for k in entered), 366 if int(year) % 4 == 0 else 365
    if total_days > calendar_days:
        raise ValueError(f"inputs.md: {' + '.join(entered)} = {total_days} days, more than the year has.")
    if inp.get("bundesland"):
        possible = workdays.commute_days(year, inp["bundesland"])["working_days_after_holidays"]
    else:
        possible = 262
    if total_days > possible:
        opened.append(f"Days in inputs.md add up to {total_days}, but {year} has about {possible} working days (Monday to Friday). "
                      "Check them; a day at the office does not normally count as a home-office day too.")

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
        for it in eq["items"]:
            if it["method"] == "no date":
                opened.append(f"Equipment '{it['name']}' has no purchase date and is not counted; add date= from the receipt.")
    homes = []
    for h_ in inp["second_home"]:
        r_ = calc.second_home(year, **{k: x for k, x in h_.items() if k != "name"})
        warn(r_["warnings"])
        homes.append(dict(r_, name=h_.get("name", "second home"), inputs=h_))
    trips = []
    for t_ in inp["business_trip"]:
        r_ = calc.business_trip(year, **{k: x for k, x in t_.items() if k != "name"})
        warn(r_["warnings"])
        trips.append(dict(r_, name=t_.get("name", "business trips"), inputs=t_))
    union = inp.get("union_fees", 0.0) + inp.get("spouse_union_fees", 0.0)
    if inp.get("spouse_union_fees") and earners != 2:
        raise ValueError("inputs.md has spouse_union_fees but no spouse_gross.")
    if union and not fig.get("union_fees_on_top") and inp.get("spouse_union_fees"):
        raise ValueError(f"inputs.md: for {year} add the spouse's union fees to spouse_werbungskosten.")
    fixed = sum(t_["deductible"] for t_ in trips) + filing_counted + inp.get("other_werbungskosten", 0.0) + sum(h_["deductible"] for h_ in homes)
    certain = sum(x["amount"] for x in wk.values()) + fixed
    borderline = (eq["borderline_total"] if eq else 0.0) + inp.get("account_fees", 0.0) \
        + inp.get("borderline_werbungskosten", 0.0)
    cmp_ = calc.compare_werbungskosten(year, wk.get("commute", {}).get("amount", 0.0),
                                       wk.get("homeoffice", {}).get("amount", 0.0),
                                       fixed)
    warn(cmp_["warnings"])

    # --- Vorsorge ---
    vkeys = ("rv_employee", "rv_employer", "kv_total", "kv_employer", "pv_total", "pv_employer", "alv")
    v = calc.vorsorge(year, employer_subsidy_persons=2 if joint else 1, statutory_kv=not inp.get("private_kv", False),
                      **{k: dv.get(k, 0.0) for k in vkeys})
    warn(v["warnings"])
    if earners == 2 and "spouse_vorsorge" not in inp:
        opened.append("spouse_vorsorge is empty: the spouse's insurance contributions are not counted (run `calc vorsorge` "
                      "with the spouse's certificate and enter total_deductible).")

    # --- support for relatives (Anlage Unterhalt) and household tax reduction (par. 35a) ---
    support = []
    for i, person in enumerate(inp["support"], 1):
        u = calc.unterhalt(year, group=int(person["group"]) if "group" in person else None, country=person.get("country"),
                           paid=person["paid"], own_income=person.get("own_income", 0.0),
                           kv_pv_paid=person.get("kv_pv", 0.0), other_supporters_paid=person.get("other_supporters", 0.0), months=person.get("months", 12))
        warn(u["warnings"])
        name = person.get("name", f"person {i}")
        if "own_income" not in person:
            opened.append(f"Support for {name}: own_income not given, calculated with 0.")
        support.append(dict(u, name=name))
    support_total = sum(u["deductible"] for u in support)
    house = None
    if inp.get("household_services") or inp.get("craftsman_labour") or inp.get("household_minijob"):
        house = calc.household(year, inp.get("craftsman_labour", 0.0), inp.get("household_services", 0.0), inp.get("household_minijob", 0.0))
        warn(house["warnings"])

    # --- estimate ---
    church_paid = dv.get("kirchensteuer", 0.0) + inp.get("spouse_kirchensteuer", 0.0)
    if church_paid:
        warn(["Withheld church tax was added to the Sonderausgaben. Subtract church tax refunded to you in the year, and add "
              "church tax paid for earlier years, in the sonderausgaben line."])
    n_children = inp.get("children", 0)
    if n_children and not joint and "single_parent" not in inp:
        opened.append("single_parent is empty: the single-parent relief (Entlastungsbetrag fuer Alleinerziehende, par. 24b EStG) is "
                      "not counted. Enter yes if you live with your child and no other adult, else no.")
    if joint and inp.get("single_parent"):
        raise ValueError("inputs.md: single_parent and joint cannot both be yes.")
    for key in ("childcare", "school_fees"):
        if len(inp[key]) > n_children:
            raise ValueError(f"inputs.md: {len(inp[key])} {key} lines but children: {n_children}. Use one line per child.")
    fam = calc.family(year, single_parent=inp.get("single_parent", False), children=n_children,
                      months=inp.get("single_parent_months", 12), childcare=[c["costs"] for c in inp["childcare"]],
                      school_fees=[c["costs"] for c in inp["school_fees"]])
    ali = [dict(calc.alimony(year, a["paid"], a.get("insurance", 0.0)), name=a.get("name", "ex-spouse")) for a in inp["alimony"]]
    for a in ali:
        warn(a["warnings"])
    if len(inp["training"]) > (2 if joint else 1):
        raise ValueError("inputs.md: use one training line per person (you and, if joint, your spouse).")
    train = calc.training(year, [x["costs"] for x in inp["training"]]) if inp["training"] else None
    if train:
        warn(train["warnings"])
    if not joint and any(str(p_.get("owner", "me")).lower() == "spouse" for p_ in inp["pension"]):
        raise ValueError("inputs.md: a spouse's pension only counts with joint: yes.")
    extra = calc.other_income(year, inp["pension"], inp.get("alimony_received", 0.0)) \
        if inp["pension"] or inp.get("alimony_received") else None
    if extra:
        warn(extra["warnings"])
    if fam["single_parent_relief"] or fam["sonderausgaben_total"]:
        warn(fam["warnings"])
    dis = calc.disability(year, inp["disability"], inp["care"]) if inp["disability"] or inp["care"] else None
    if dis:
        warn(dis["warnings"])
    if len(inp["child_away"]) > n_children:
        raise ValueError("inputs.md: more child_away lines than children.")
    away = calc.child_away(year, [dict({"share": 1 if joint else 0.5}, **{k: x for k, x in c.items() if k != "name"})
                                  for c in inp["child_away"]]) if inp["child_away"] else None
    if away:
        warn(away["warnings"])
    medical_costs = inp.get("medical_costs", 0.0) + (dis["travel_flat_rate_total"] if dis else 0.0)
    if medical_costs:
        warn(calc.medical(year, medical_costs, 0)["warnings"])
    fig = Figures(year)
    threshold = fig.get("filing_threshold_wage_replacement")
    if inp.get("wage_replacement"):
        warn(fig.warnings() + [f"Wage replacement raises the tax rate (Progressionsvorbehalt) and makes filing mandatory above "
                               f"{threshold} EUR a year; the calculation is approximate."])
    if "certificates" in dv:
        opened.append("Several certificates: filing is mandatory if you had two jobs at the same time (Steuerklasse 6).")
    common = dict(joint=joint, wage_earners=earners, sonderausgaben=inp.get("sonderausgaben", 0.0) + church_paid + fam["sonderausgaben_total"]
                  + sum(a["deductible"] for a in ali) + (train["deductible"] if train else 0.0),
                  other_income=extra["taxable_total"] if extra else 0.0, union_fees=union,
                  single_parent_relief=fam["single_parent_relief"], medical_costs=medical_costs,
                  wage_replacement=inp.get("wage_replacement", 0.0), child_share=child_share,
                  vorsorge_deductible=v["total_deductible"] + inp.get("spouse_vorsorge", 0.0)
                  + (extra["insurance"] if extra else 0.0),
                  other_deductions=support_total + (away["deductible"] if away else 0.0) + (dis["allowance_total"] if dis else 0.0), spouse_werbungskosten=inp.get("spouse_werbungskosten", 0.0),
                  tax_reduction=house["total_tax_reduction"] if house else 0.0, children=inp.get("children", 0),
                  kindergeld_months=inp.get("kindergeld_months", 12 if inp.get("children") else 0),
                  withheld_lohnsteuer=withheld, withheld_soli=dv.get("soli", 0.0) + inp.get("spouse_soli", 0.0),
                  withheld_kirchensteuer=dv.get("kirchensteuer", 0.0) + inp.get("spouse_kirchensteuer", 0.0),
                  church_rate=inp.get("church_rate", 0.0),
                  kap_interest=inp.get("kap_interest", 0.0), kap_withheld=inp.get("kap_withheld"),
                  kap_allowance_used=inp.get("kap_allowance_used", 0.0))
    est = calc.estimate(year, gross_all, certain_werbungskosten=certain, borderline_werbungskosten=borderline, **common)
    warn(est["warnings"])
    kap_refund = est.get("kap", {}).get("refund_from_declaring", 0.0)
    if kap_refund < 0:
        opened.append(f"Anlage KAP would cost {_eur(-kap_refund)}, not counted here. Check the bank's certificate: if tax was withheld "
                      "correctly you need not declare it; if the bank withheld too little or none, you must.")
        kap_refund = 0.0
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
            cert2 = c2 + h2 + fixed
            e2 = calc.estimate(year, gross_all, certain_werbungskosten=cert2, borderline_werbungskosten=borderline,
                               **common)
            sens.append({"office_days": o, "refund_range": e2["refund_range"]})

    out.update({
        "inputs": inp, "documents": {k: v_ for k, v_ in dv.items()},
        "werbungskosten": {"commute": wk.get("commute"), "homeoffice": wk.get("homeoffice"),
                           "filing_costs": filing_counted, "second_homes": homes, "business_trips": trips, "union_fees": round(union, 2), "other_certain": inp.get("other_werbungskosten", 0.0),
                           "equipment": eq, "account_fees": inp.get("account_fees", 0.0),
                           "other_borderline": inp.get("borderline_werbungskosten", 0.0),
                           "certain_total": round(certain, 2), "borderline_total": round(borderline, 2),
                           "pauschbetrag": cmp_["pauschbetrag"], "itemise": cmp_["itemise"]},
        "support": support, "support_total": round(support_total, 2), "household": house, "family": fam, "child_away": away, "alimony": ali, "training": train, "other_income": extra, "disability": dis, "medical_costs": medical_costs, "church_paid": round(church_paid, 2), "assumed": assumed,
        "vorsorge": v, "estimate": est, "kap_refund": kap_refund,
        "total_range": [round(est["refund_range"][0] + kap_refund, 2), round(est["refund_range"][1] + kap_refund, 2)],
        "sensitivity": sens,
    })
    tax_file = private_dir / "my-tax-data.md"
    answers = tax_file.read_text(encoding="utf-8-sig") if tax_file.is_file() else ""
    items = intake.parse(answers)
    allowance_answer = consistency._get(items, "freibetrag entered in your elstam")
    reasons = filing_mod.duty(threshold, dv.get("steuerklasse"), joint, earners == 2,
                              faktor=consistency._yes(consistency._get(items, "faktorverfahren")),
                              wage_replacement=inp.get("wage_replacement", 0.0),
                              other_income=extra["taxable_total"] if extra else 0.0,
                              allowance=bool(allowance_answer) and not consistency._no(allowance_answer)
                              and allowance_answer.lower() not in intake.UNKNOWN)
    out["filing_reasons"] = reasons
    try:
        out["deadline"] = deadlines.status(year, mandatory=bool(reasons), state=inp.get("bundesland"))
    except KeyError as err:
        opened.append(str(err))
    if tax_file.is_file():
        out["crosscheck"] = consistency.check(answers, dv) + consistency.check_inputs(answers, inp)
        r = intake.check(tax_file)
        if r["unanswered"] or r["to_confirm"] or r["unknown"]:
            opened.append(f"Intake: {len(r['unanswered'])} unanswered, {len(r['to_confirm'])} to confirm, "
                          f"{len(r['unknown'])} unknown (python -m taxhelper intake-check).")
    else:
        opened.append("private/my-tax-data.md not found: run the intake.")
    return out


def _eur(x):
    return f"{x:,.2f} EUR"


def _family_lines(s):
    fam, dis, est, L = s["family"], s["disability"], s["estimate"]["certain_only"], []
    if s["other_income"]:
        o = s["other_income"]
        L += [f"- Pension {r['name']}: {_eur(r['amount'])}, tax-free {_eur(r['tax_free'])}, taxable {_eur(r['taxable'])}" for r in o["rows"]]
        L.append(f"- Pension and alimony income, taxable after the flat amount: {_eur(o['taxable_total'])}")
    L += [f"- Alimony to {a['name']}: {_eur(a['deductible'])}" for a in s["alimony"]]
    if s["training"]:
        L.append(f"- First training or degree: {_eur(s['training']['deductible'])}")
    if fam["single_parent_relief"]:
        L.append(f"- Single-parent relief: {_eur(fam['single_parent_relief'])}")
    if s["child_away"]:
        L.append(f"- Child in training away from home: {_eur(s['child_away']['deductible'])}")
    if fam["childcare_deductible"]:
        L.append(f"- Childcare costs, deductible: {_eur(fam['childcare_deductible'])}")
    if fam["school_fees_deductible"]:
        L.append(f"- School fees, deductible: {_eur(fam['school_fees_deductible'])}")
    if dis:
        L += [f"- Allowance, {r['name']}: {_eur(r['allowance'])}" for r in dis["rows"]]
    if s["medical_costs"]:
        L.append(f"- Medical and similar costs: {_eur(s['medical_costs'])}, own burden {_eur(est['medical_own_burden'])}, "
                 f"deductible {_eur(est['medical_deductible'])}")
    return L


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
    for h in w["second_homes"]:
        L.append(f"| Second household: {h['name']} | {_eur(h['deductible'])} | rent {_eur(h['rent'])}, trips home "
                 f"{_eur(h['trips_home'])}, meals {_eur(h['meals'])}, other {_eur(h['other'])}, minus reimbursed {_eur(h['reimbursed'])} |")
    for t in w["business_trips"]:
        L.append(f"| Business trips: {t['name']} | {_eur(t['deductible'])} | travel {_eur(t['travel'])}, lodging {_eur(t['lodging'])}, "
                 f"meals {_eur(t['meals'])}, other {_eur(t['other'])}, minus reimbursed {_eur(t['reimbursed'])} |")
    if w["other_certain"]:
        L.append(f"| Other work costs | {_eur(w['other_certain'])} | inputs.md |")
    L.append(f"| **Certain total** | **{_eur(w['certain_total'])}** | Pauschbetrag {w['pauschbetrag']:,} EUR; "
             f"{'itemise' if w['itemise'] else 'Pauschbetrag is higher'} |")
    if w["union_fees"]:
        L.append(f"| Union fees | {_eur(w['union_fees'])} | {'on top of the Pauschbetrag' if s['year'] >= 2026 else 'part of the work costs'} |")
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
          *[f"- Support for {u['name']}: {_eur(u['deductible'])} deductible of {_eur(u['paid'])} paid" for u in s["support"]],
          *([f"- Household services and craftsmen: {_eur(s['household']['total_tax_reduction'])} directly off the tax"]
            if s["household"] else []),
          *([f"- Church tax withheld, counted as Sonderausgaben: {_eur(s['church_paid'])}"] if s["church_paid"] else []),
          *([f"- Wage replacement (raises the tax rate): {_eur(s['inputs']['wage_replacement'])}"]
            if s["inputs"].get("wage_replacement") else []),
          *_family_lines(s),
          "", "## Result", *[f"- **ASSUMED:** {a}" for a in s["assumed"]],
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
        a, reg = d.get("applicable"), d.get("regular")
        if s["filing_reasons"] and a:
            L.append(f"- You must file (par. 46 EStG): {'; '.join(s['filing_reasons'])}. Deadline {a['effective']} "
                     f"({a['days_left']} days left)")
        elif a:
            L.append(f"- No duty to file found: filing looks voluntary, possible until {a['effective']}. Other reasons can apply "
                     "(a letter from the Finanzamt, several jobs at once, income without wage tax, divorce and remarriage)"
                     + (f"; then the deadline is {reg['effective']}." if reg else "."))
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
