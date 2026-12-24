"""Generic consistency checks on private/my-tax-data.md, optionally against values read from documents.

Rules: documents win over typed answers; nothing is inferred; every finding is a question to resolve, not a verdict.
"""
import re

from . import intake


def num(s):
    """First number in a string, understanding 1.234,56 and 1,234.56. Returns None if none."""
    # thousands may be written with a space or apostrophe: 1 200,50 or 1'200.50
    s = re.sub(r"(?<![\d.,])\d{1,3}(?:[ \u00a0\u202f'\u2019]\d{3})+(?!\d)", lambda g: re.sub(r"\D", "", g.group(0)), s or "")
    m = re.search(r"\d[\d.,]*", s)
    if not m:
        return None
    t = m.group(0).rstrip(".,")
    if "," in t and "." in t:
        t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
    elif "," in t:
        t = t.replace(",", "") if re.fullmatch(r"\d{1,3}(,\d{3})+", t) else t.replace(",", ".")
    elif "." in t and re.fullmatch(r"\d{1,3}(\.\d{3})+", t):
        t = t.replace(".", "")
    try:
        return float(t)
    except ValueError:
        return None


def _get(items, *needles):
    for _s, label, value in items:
        if all(n in label.lower() for n in needles):
            return value
    return ""


def _yes(v):
    return v.strip().lower().startswith(("yes", "y ", "ja", "true"))


def _no(v):
    return v.strip().lower().startswith(("no", "none", "nein", "0", "n/a"))


def check(text, docs=None):
    """docs: optional dict with keys steuerklasse, gross, lohnsteuer, soli, kirchensteuer (values from documents)."""
    docs = docs or {}
    items = intake.parse(text)
    out = []

    def add(level, msg):
        out.append((level, msg))

    marital = _get(items, "marital status").lower()
    married = any(k in marital for k in ("married", "registered partnership", "verheiratet"))
    single = any(k in marital for k in ("single", "divorced", "widowed", "ledig", "geschieden"))
    klasse = num(_get(items, "your steuerklasse"))
    s_klasse = _get(items, "spouse steuerklasse")
    spouse_here = _get(items, "spouse lives with you")
    separated = _get(items, "permanently separated")
    pref = _get(items, "preferred assessment").lower()
    spouse_emp = _get(items, "spouse employment").lower()
    church = _get(items, "church tax applies")
    gross = num(_get(items, "bruttoarbeitslohn"))
    lst = num(_get(items, "einbehaltene lohnsteuer"))
    soli = num(_get(items, "solidarit"))
    kist = num(_get(items, "einbehaltene kirchensteuer"))
    children = _get(items, "number of children")

    if single and klasse in (3, 4, 5):
        add("CONFLICT", f"Marital status says single/divorced/widowed but Steuerklasse is {int(klasse)} (3 to 5 are for married couples; widowed can differ in the year after death).")
    if married and klasse in (1, 2) and not (_yes(separated) or _no(spouse_here)):
        add("CHECK", f"Married and not separated, with the spouse in Germany, but Steuerklasse is {int(klasse)}. Normally 3, 4 or 5. Check the Lohnsteuerbescheinigung.")
    if single and "joint" in pref:
        add("CONFLICT", "Joint assessment is only for married couples or registered partners.")
    if married and "joint" in pref and (spouse_here.lower().startswith("no") or _yes(separated)):
        add("CONFLICT", "Joint assessment needs both spouses fully tax-liable in Germany and not permanently separated. Confirm with a Steuerberater or Lohnsteuerhilfeverein.")
    if klasse == 3 and spouse_emp and not spouse_emp.startswith(("none", "n/a")):
        add("CHECK", "Steuerklasse 3 normally means the spouse has no or low income (class 5 for the spouse if both work). Check the spouse's class and income.")
    if klasse == 5 and spouse_emp.startswith(("none", "n/a")):
        add("CHECK", "Steuerklasse 5 normally pairs with a spouse in class 3 who works. Check.")
    if klasse in (3, 5) and spouse_emp.startswith(("employed", "yes")):
        add("INFO", "Both spouses have wages with Steuerklasse 3 and 5: filing is mandatory (par. 46 Abs. 2 Nr. 3a EStG).")
    if klasse == 3 and spouse_emp.startswith(("none", "n/a")) and _get(items, "filing is mandatory").lower().startswith("mandatory"):
        add("CHECK", "Steuerklasse 3 alone does not make filing mandatory when the spouse has no wages. Check for another reason "
                     "(par. 46 EStG), for example a Freibetrag, benefits above 410 EUR or a letter from the Finanzamt.")
    if s_klasse and klasse and s_klasse.strip().lower() not in ("n/a", "none", "unknown"):
        sk = num(s_klasse)
        if sk:
            pair = (int(klasse), int(sk))
            if pair in ((3, 3), (5, 5)):
                add("CONFLICT", f"Both spouses cannot have Steuerklasse {pair[0]}: class 3 pairs with 5, and 4 with 4. "
                                "A spouse without wages often has no class at all (answer n/a). Check the ELStAM or the certificate.")
            elif pair not in ((3, 5), (5, 3), (4, 4)):
                add("CHECK", f"Steuerklasse combination {pair[0]} and {pair[1]} is unusual for spouses (usual: 3/5, 4/4, 4 with Faktor).")
    if church and kist is not None:
        if _no(church) and kist > 0:
            add("CONFLICT", "Typed: no church tax, but church tax was withheld according to the Lohnsteuerbescheinigung line.")
        if _yes(church) and kist == 0:
            add("CHECK", "Typed: church tax applies, but withheld church tax is 0. Check which line and whether a spouse's share is shown.")
    if gross is not None and lst is not None:
        if gross <= 0:
            add("CONFLICT", "Gross wage is 0 or negative.")
        elif lst > gross:
            add("CONFLICT", "Lohnsteuer withheld is higher than the gross wage; the lines are probably swapped or mistyped.")
        elif lst > 0.45 * gross:
            add("CONFLICT", f"Lohnsteuer is {lst / gross:.0%} of gross, above the top rate of 45%; probably a mistyped figure.")
        if soli is not None and soli > lst:
            add("CONFLICT", "Soli withheld is higher than Lohnsteuer; check the lines.")
    for key, val, label in (("gross", gross, "gross wage"), ("lohnsteuer", lst, "Lohnsteuer"),
                            ("soli", soli, "Soli"), ("kirchensteuer", kist, "church tax")):
        if key in docs and val is not None and abs(float(docs[key]) - val) > 1:
            add("CONFLICT", f"{label}: typed {val:,.2f} but the document shows {float(docs[key]):,.2f}. The document wins; fix the typed value.")
    if "steuerklasse" in docs and klasse is not None and int(docs["steuerklasse"]) != int(klasse):
        add("CONFLICT", f"Steuerklasse: typed {int(klasse)} but the document shows {int(docs['steuerklasse'])}. The document wins.")
    if children and _no(children) and _yes(_get(items, "kindergeld received")):
        add("CONFLICT", "No children typed, but Kindergeld received is yes.")

    # --- additional scenario checks ---
    tax_year = None
    ty = re.search(r"(20\d\d)", _get(items, "tax year"))
    if ty:
        tax_year = int(ty.group(1))
    birth_text = _get(items, "each child's birth")
    years = [int(y) for y in re.findall(r"(?<!\d)(19\d\d|20\d\d)(?!\d)", birth_text)]
    n_children = num(children) if children else None
    if tax_year and years:
        for y in years:
            if y > tax_year:
                add("CONFLICT", f"A child is born in {y}, after the tax year {tax_year}.")
            elif tax_year - y >= 18 and _no(_get(items, "child over 18")):
                add("CHECK", f"A child born in {y} is 18 or older in {tax_year}, but 'child over 18 in education' is n/a or no. "
                             "Check the conditions for Kindergeld.")
        if n_children is not None and int(n_children) != len(years) and not _no(children):
            add("CHECK", f"{int(n_children)} children typed but {len(years)} birth years found. Check both answers.")
        kg_months = num(_get(items, "kindergeld received"))
        if kg_months is not None and any(y == tax_year for y in years) and kg_months >= 12:
            add("CHECK", "A child was born in the tax year, so Kindergeld cannot cover all 12 months for that child. Check the months.")
    homeoffice_days = num(_get(items, "home office days"))
    weekend_days = num(_get(items, "weekend, holiday or on-call"))
    home_work = (homeoffice_days or 0) + (weekend_days or 0)
    internet = _get(items, "phone and internet share")
    equipment = _get(items, "work equipment")
    if internet and not _no(internet) and not home_work:
        add("CHECK", "Phone or internet is claimed for work, but there are no home-office or on-call days at home. "
                     "Only the part you really use for work counts; keep a log. A claim for days covered by the "
                     "Tagespauschale (home-office flat rate) should not be made twice.")
    if equipment and not _no(equipment) and not home_work and "home" in equipment.lower():
        add("CHECK", "Work equipment is said to be used at home, but there are no home-office or on-call days at home. Keep proof of the work use.")
    ticket = _get(items, "jobticket or deutschlandticket")
    own_ticket = num(_get(items, "public transport ticket costs"))
    if own_ticket and own_ticket > 0 and ticket and not _no(ticket):
        add("CHECK", "Own ticket costs are entered next to an employer Jobticket. Tax-free employer benefits reduce the commute "
                     "deduction; own costs only count above the flat rate.")
    if docs.get("commute_benefit") and docs["commute_benefit"] > 0:
        if _no(_get(items, "company car, jobticket")):
            add("CONFLICT", "The document shows a tax-free employer commute benefit, but the typed answer says no Jobticket or "
                            "travel allowance. The document wins.")
        if own_ticket and own_ticket > 0:
            add("CHECK", "An employer commute benefit is shown and you also entered own ticket costs; the benefit reduces the deduction.")
    rv_e, rv_a = docs.get("rv_employee"), docs.get("rv_employer")
    if rv_e and rv_a and abs(rv_e - rv_a) > 0.02 * max(rv_e, rv_a):
        add("CHECK", "Employee and employer pension shares differ by more than 2%; they are normally equal. Check the lines.")
    if rv_e and docs.get("gross") and rv_e > 0.10 * docs["gross"]:
        add("CHECK", "The employee pension share is above 10% of gross; check the lines.")
    if docs.get("kv_total") and docs.get("kv_employer") and docs["kv_total"] < 1.5 * docs["kv_employer"]:
        add("CHECK", "Health insurance: the employee line looks lower than 1.5 times the employer subsidy. Check whether the line holds "
                     "total contributions or the employee share only, before using it in calc vorsorge.")
    if docs.get("pv_total") and docs.get("pv_employer") and docs["pv_total"] < 1.5 * docs["pv_employer"]:
        add("CHECK", "Care insurance: the employee line looks lower than 1.5 times the employer subsidy. Check the line label.")
    ca_det = _get(items, "capital income details")
    interest = _get(items, "interest, dividends")
    if interest and _yes(interest) and not ca_det:
        add("CHECK", "Capital income is given but its details (German or foreign bank, tax withheld, Freistellungsauftrag) are missing.")
    if ca_det and any(w in ca_det.lower() for w in ("abroad", "foreign", "non-german")):
        add("CHECK", "Capital income at a foreign bank is out of scope for this guide; see a Steuerberater or Lohnsteuerhilfeverein.")

    # --- documents file belongs to the tax year ---
    doc_year = docs.get("tax_year")
    if docs and tax_year:
        if doc_year and int(doc_year) != tax_year:
            add("CONFLICT", f"private/documents.md holds values for tax year {int(doc_year)}, but my-tax-data.md is for "
                            f"{tax_year}. Archive the old file (`new-year` does this) and enter this year's certificate.")
        elif not doc_year and any(k in docs for k in ("gross", "lohnsteuer", "kv_total")):
            add("CHECK", f"private/documents.md has no tax_year line; confirm its values are from the {tax_year} "
                         f"certificate and add '- tax_year: {tax_year}'.")

    # --- children: allowance count on the certificate and Kindergeld amount ---
    kfb = docs.get("kinderfreibetraege")
    if kfb is not None and n_children is not None and klasse is not None:
        per_child = {3: 1.0, 1: 0.5, 2: 0.5, 4: 0.5}.get(int(klasse))
        if per_child is not None:
            expected = per_child * int(n_children)
            if abs(kfb - expected) > 0.01:
                add("CHECK", f"The certificate shows {kfb:g} Kinderfreibetraege; with {int(n_children)} child(ren) and "
                             f"Steuerklasse {int(klasse)} it is normally {expected:g} (children over 18 are only included "
                             "on request). Check the children in your ELStAM. It only changes Soli and church tax "
                             "withheld during the year; the return itself uses Anlage Kind.")
    kg_text = _get(items, "kindergeld received")
    kg_amount = re.search(r"(\d[\d.,]*)\s*(?:eur|€|euro)", kg_text, re.I)
    if kg_amount and n_children and tax_year:
        try:
            from .figures import Figures
            rate = Figures(tax_year).get("kindergeld_monthly_per_child")
        except (KeyError, ValueError):
            rate = None
        amount = num(kg_amount.group(1))
        if rate and amount:
            ok = {rate * k * m for k in range(1, int(n_children) + 1) for m in (1, 12)}
            if not any(abs(amount - v) < 1 for v in ok):
                add("CHECK", f"Kindergeld typed as {amount:,.2f} EUR, but {tax_year} Kindergeld is {rate} EUR per child "
                             f"and month ({rate * int(n_children)} EUR a month for {int(n_children)}). Check the amount "
                             "and the months.")

    # --- Bundesland (public holidays, commute-days) ---
    if docs.get("bundesland"):
        from . import workdays
        try:
            doc_state = workdays.state_code(docs["bundesland"])
        except ValueError:
            doc_state = None
            add("CHECK", f"bundesland '{docs['bundesland']}' in private/documents.md is not a known state.")
        typed_raw = _get(items, "own or rent your home")
        typed = typed_raw.lower()
        # codes only in capitals (BY, BE, ...), so English words like "by" or "be" do not count
        typed_states = {code for code in workdays.STATES if re.search(rf"\b{code}\b", typed_raw)}
        typed_states |= {code for alias, code in workdays._ALIASES.items() if re.search(rf"\b{re.escape(alias)}\b", typed)}
        if doc_state and typed_states and doc_state not in typed_states:
            add("CHECK", f"Bundesland: typed {', '.join(sorted(typed_states))}, documents say {doc_state}. Did you move "
                         "during the year? The state decides public holidays (commute-days) and a move can add costs.")
    return out


def check_inputs(text, inputs):
    """Compare private/inputs.md (facts used by `summary`) with the intake answers. Blank answers are skipped."""
    items, out = intake.parse(text), []

    def answer(*needles):
        v = _get(items, *needles).strip()
        return "" if v.lower() in intake.UNKNOWN else v

    def differ(label, typed, used):
        out.append(("CONFLICT", f"{label}: the intake says {typed}, but inputs.md uses {used}. Ask the user and fix one of them."))

    year = re.search(r"20\d\d", answer("tax year"))
    if year and inputs.get("tax_year") and int(year.group(0)) != inputs["tax_year"]:
        differ("Tax year", year.group(0), inputs["tax_year"])
    pref = answer("preferred assessment").lower()
    if "joint" in inputs and pref.startswith(("joint", "separate")) and pref.startswith("joint") != inputs["joint"]:
        differ("Assessment", pref.split()[0], "joint" if inputs["joint"] else "separate")
    kids = answer("number of children")
    if kids and "children" in inputs:
        n = 0 if _no(kids) else num(kids)
        if n is not None and int(n) != inputs["children"]:
            differ("Children", int(n), inputs["children"])
    emp = answer("spouse employment").lower()
    if emp.startswith(("none", "n/a")) and inputs.get("spouse_gross"):
        differ("Spouse wages", "no employment", f"{inputs['spouse_gross']:,.2f} EUR")
    if emp.startswith(("employed", "yes")) and inputs.get("joint") and not inputs.get("spouse_gross"):
        out.append(("CHECK", "The intake says the spouse is employed, but inputs.md has no spouse_gross."))
    church = answer("church tax applies")
    if church and "church_rate" in inputs and (_yes(church) or _no(church)) and _yes(church) != bool(inputs["church_rate"]):
        differ("Church tax", church.split()[0], f"rate {inputs['church_rate']:g}")
    for label, needle, key, tol in (("Office days", "commute working days", "office_days", 0.5),
                                    ("Home-office days", "home office days", "home_office_days", 0.5),
                                    ("Commute km", "commute one-way", "km_one_way", 0.5),
                                    ("Interest", "interest, dividends", "kap_interest", 1)):
        v = answer(needle)
        n = num(v) if re.search(r"\d", v) else None
        if n is not None and key in inputs and abs(n - inputs[key]) > tol:
            differ(label, f"{n:g}", f"{inputs[key]:g}")
    for label, needle, keys in (("Disability or care grade", "disability or care grade", ("disability", "care")),
                                ("Second household or moving", "moving costs for work", ("second_home", "other_werbungskosten")),
                                ("Pension", "pension or other retirement", ("pension",)),
                                ("Union fees", "union or professional", ("union_fees", "other_werbungskosten")),
                                ("First training or degree", "first degree", ("training", "other_werbungskosten")),
                                ("Alimony or school fees", "alimony to an ex-spouse", ("alimony", "school_fees")),
                                ("Medical costs", "medical costs", ("medical_costs",)),
                                ("Care or funeral costs", "care costs or funeral", ("medical_costs",)),
                                ("Childcare or school costs", "childcare or school", ("childcare", "school_fees")),
                                ("Wage replacement", "wage replacement received", ("wage_replacement",)),
                                ("Interest or dividends", "interest, dividends", ("kap_interest",)),
                                ("Support for relatives", "do you support anyone", ("support",)),
                                ("Craftsman invoices", "craftsman invoices", ("craftsman_labour",)),
                                ("Household minijob", "minijob household", ("household_minijob",)),
                                ("Household services", "cleaning, gardening", ("household_services",))):
        v = answer(needle)
        if v and not _no(v) and not any(inputs.get(k) for k in keys):
            out.append(("CHECK", f"{label}: answered in the intake, but not in inputs.md ({', '.join(keys)}), so the estimate leaves it out."))
        if v and _no(v) and any(inputs.get(k) for k in keys):
            differ(label, "none", "an amount")
    return out


def format_report(findings):
    if not findings:
        return "No conflicts found by the automatic checks. This does not prove the answers are right."
    order = {"CONFLICT": 0, "CHECK": 1, "INFO": 2}
    lines = [f"{lvl}: {msg}" for lvl, msg in sorted(findings, key=lambda x: order[x[0]])]
    if any(l == "CONFLICT" for l, _ in findings):
        lines.append("\nResolve every CONFLICT before estimating anything. Documents take precedence over typed answers.")
    return "\n".join(lines)
