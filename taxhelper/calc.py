"""Deterministic calculations. No LLM involved. Every result lists figures that are not fully verified."""
from . import laender
from .figures import Figures


def _r(x):
    return round(x + 1e-9, 2)


def _non_negative(**kw):
    for name, v in kw.items():
        if v is None or v < 0:
            raise ValueError(f"{name} must be >= 0 (got {v})")


def commute(year, km_one_way, days, uses_car=True):
    _non_negative(km=km_one_way, days=days)
    f = Figures(year)
    km = int(km_one_way)  # only full kilometres count
    t = f.get("commute_threshold_km")
    r1 = f.get("commute_rate_first_km")
    r2 = f.get("commute_rate_beyond_km")
    per_day = min(km, t) * r1 + max(km - t, 0) * r2
    total = per_day * days
    cap_note = None
    if not uses_car:
        cap = f.get("commute_cap_without_car")
        if total > cap:
            total, cap_note = cap, f"Capped at {cap} EUR (no own car)."
    return {"amount": _r(total), "per_day": _r(per_day), "km_counted": km, "days": days,
            "note": cap_note, "warnings": f.warnings()}


def homeoffice(year, days):
    _non_negative(days=days)
    f = Figures(year)
    d = min(days, f.get("homeoffice_max_days"))
    return {"amount": _r(d * f.get("homeoffice_per_day")), "days_counted": d,
            "note": ("Conditions apply (e.g. another workplace). A day generally counts either as a home office day "
                     "or as a commute day, not both; check current rules."), "warnings": f.warnings()}


def compare_werbungskosten(year, commute_amount=0.0, homeoffice_amount=0.0, other_costs=0.0):
    _non_negative(commute=commute_amount, homeoffice=homeoffice_amount, other=other_costs)
    f = Figures(year)
    total = commute_amount + homeoffice_amount + other_costs
    pausch = f.get("arbeitnehmer_pauschbetrag")
    extra = max(0.0, total - pausch)
    return {"total_itemised": _r(total), "pauschbetrag": pausch, "itemise": total > pausch,
            "extra_deduction_over_pauschbetrag": _r(extra), "warnings": f.warnings(),
            "note": "Extra deduction is a deduction from taxable income, not a refund amount."}


def _tarif(f, zve):
    """Tariff of par. 32a Abs. 1 EStG for a single person. zve is floored to whole euros, the result too."""
    x = int(zve + 1e-9)
    g = f.get("grundfreibetrag")
    if x <= g:
        return 0
    if x <= f.get("tarif_z2_end"):
        y = (x - g) / 10000
        t = (f.get("tarif_z2_coef") * y + 1400) * y
    elif x <= f.get("tarif_z3_end"):
        z = (x - f.get("tarif_z2_end")) / 10000
        t = (f.get("tarif_z3_coef") * z + 2397) * z + f.get("tarif_z3_const")
    elif x <= f.get("tarif_z4_end"):
        t = 0.42 * x - f.get("tarif_z4_sub")
    else:
        t = 0.45 * x - f.get("tarif_z5_sub")
    return int(t + 1e-9)


def income_tax(year, zve):
    """Income tax on a taxable income (zvE) for one person. Excludes Soli, Kirchensteuer and special rules."""
    _non_negative(zve=zve)
    f = Figures(year)
    return {"zve": int(zve), "income_tax": _tarif(f, zve),
            "note": "Tariff income tax only: no Solidaritaetszuschlag, Kirchensteuer, Progressionsvorbehalt or Tarifermaessigungen.",
            "warnings": f.warnings()}


def splitting(year, zve_joint, zve_spouse=0.0, zve_self=None):
    """Joint assessment (Splitting, par. 32a Abs. 5 EStG) versus two separate assessments.

    zve_joint: taxable income of the couple together (after all deductions).
    zve_spouse / zve_self: each person's own taxable income for the separate case. If zve_self is omitted it
    is zve_joint - zve_spouse. Taxable income is NOT gross salary: use a prior Steuerbescheid or an ELSTER estimate.
    """
    _non_negative(zve_joint=zve_joint, zve_spouse=zve_spouse)
    if zve_self is None:
        zve_self = max(0.0, zve_joint - zve_spouse)
    _non_negative(zve_self=zve_self)
    f = Figures(year)
    joint = 2 * _tarif(f, int(zve_joint) / 2)
    separate = _tarif(f, zve_self) + _tarif(f, zve_spouse)
    warnings = f.warnings()
    if abs(zve_self + zve_spouse - zve_joint) > 1:
        warnings.append("Your and your spouse's separate incomes do not add up to the joint income; the separate "
                        "case used the separate figures you gave.")
    warnings.append("Approximation: tariff income tax only (no Soli, Kirchensteuer, Progressionsvorbehalt). "
                    "Deductions can differ between joint and separate filing; ELSTER's own calculation is authoritative.")
    return {"tax_joint": joint, "tax_separate": separate, "saving_joint": separate - joint,
            "grundfreibetrag_joint": 2 * f.get("grundfreibetrag"),
            "better": "joint" if joint <= separate else "separate",
            "note": ("Requires: married, both fully tax-liable in Germany (German residence), not permanently separated. "
                     "If you declare nothing, the Finanzamt treats a married couple as filing jointly (par. 26 Abs. 3 EStG; verify)."),
            "warnings": warnings}


def unterhalt(year, group=None, country=None, paid=0.0, own_income=0.0, kv_pv_paid=0.0, other_supporters_paid=0.0):
    """Maintenance for ONE needy relative (par. 33a Abs. 1 EStG). Call once per person (e.g. mother, father).

    paid: amounts actually paid in the year by bank transfer to the recipient's own account (no cash).
    own_income: the recipient's own income and benefits in the year, in EUR (e.g. pension).
    kv_pv_paid: health/care insurance contributions you bore for the recipient (raises the cap).
    other_supporters_paid: what other people (e.g. siblings) paid the same person; the cap is shared pro rata.
    """
    _non_negative(paid=paid, own_income=own_income, kv_pv_paid=kv_pv_paid, other_supporters_paid=other_supporters_paid)
    looked_up, matched, eu = False, None, False
    if group is None and country is not None:
        group, matched, eu = laender.lookup(country, year)
        looked_up = True
    if group not in (1, 2, 3, 4):
        raise ValueError("group must be 1, 2, 3 or 4 (or pass a known --country)")
    f = Figures(year)
    factor = f.get(f"laendergruppe_{group}_factor")
    cap = f.get("unterhalt_hoechstbetrag") * factor + kv_pv_paid
    threshold = f.get("unterhalt_eigene_einkuenfte_grenze") * factor
    own_reduction = max(0.0, own_income - threshold)
    cap_after_income = max(0.0, cap - own_reduction)
    total_paid = paid + other_supporters_paid
    share = 1.0 if other_supporters_paid == 0 or total_paid == 0 else paid / total_paid
    deductible = min(paid, cap_after_income * share)
    warnings = f.warnings()
    if looked_up:
        warnings.append(f"Country matched: {matched}, group {group}. Check it against the BMF list.")
        if int(year) not in laender.VERIFIED_YEARS:
            warnings.append(f"The country group for {year} is assumed to be the same as in 2025; check the BMF list for {year}.")
        if eu:
            warnings.append("EU/EEA country: the BMF still applies the group reduction to maintenance, but its "
                            "compatibility with EU law is doubtful; consider objecting if your assessment is reduced.")
    if int(year) < 2025:
        warnings.append("Before 2025 cash payments abroad were not yet excluded by law, but they need strict proof; "
                        "this calculator expects the amount actually proven, ideally by bank transfer.")
    warnings.append("The income threshold is also reduced by the Laendergruppe factor here; confirm this reading "
                    "in the BMF letter of 15 Oct 2025 or ELSTER's Anlage Unterhalt help.")
    return {"country": matched, "group": group, "group_factor": factor, "max_per_person": _r(cap),
            "own_income_threshold": _r(threshold), "reduction_for_own_income": _r(own_reduction),
            "max_after_own_income": _r(cap_after_income), "share_of_cap": _r(share), "paid": _r(paid),
            "deductible": _r(deductible),
            "note": ("Deduction from taxable income (außergewöhnliche Belastung, Anlage Unterhalt), not a refund amount. "
                     "Needs: recipient is needy (little or no own assets), you are legally obliged to support them, "
                     "payments by bank transfer to the recipient's own account, and proof of their income and assets."),
            "warnings": warnings}


def refund(year, zve, joint=False, withheld_lohnsteuer=0.0, withheld_soli=0.0, withheld_kirchensteuer=0.0,
           church_rate=0.0, other_prepaid=0.0, kindergeld_addback=0.0):
    """Rough estimate of the result of the assessment: tax due minus what was already withheld.

    zve: taxable income (zvE). With joint=True it is the couple's joint taxable income (Splitting).
    church_rate: 0.08 (Bayern, Baden-Wuerttemberg) or 0.09 (other Laender); 0 if no church tax. Church tax is
    computed on the income tax here; it is not deducted from zvE again (enter a zvE that already contains it).
    Result: positive refund means the Finanzamt pays you, negative means you owe.
    """
    _non_negative(zve=zve, withheld_lohnsteuer=withheld_lohnsteuer, withheld_soli=withheld_soli,
                  withheld_kirchensteuer=withheld_kirchensteuer, church_rate=church_rate, other_prepaid=other_prepaid,
                  kindergeld_addback=kindergeld_addback)
    if church_rate not in (0, 0.08, 0.09):
        raise ValueError("church_rate must be 0, 0.08 or 0.09")
    f = Figures(year)
    tax = 2 * _tarif(f, int(zve) / 2) if joint else _tarif(f, zve)
    freigrenze = f.get("soli_freigrenze_joint" if joint else "soli_freigrenze_single")
    soli = 0.0 if tax <= freigrenze else min(0.055 * tax, 0.119 * (tax - freigrenze))
    soli = int(soli * 100) / 100  # fractions of a cent are dropped (par. 4 SolzG)
    kist = tax * church_rate
    owed = tax + soli + kist + kindergeld_addback
    paid = withheld_lohnsteuer + withheld_soli + withheld_kirchensteuer + other_prepaid
    warnings = f.warnings()
    warnings.append("Estimate only: uses the tariff on the zvE you give. It ignores Progressionsvorbehalt "
                    "(wage replacement), Kindergeld/Kinderfreibetrag comparison, Tarifermaessigungen, and the household "
                    "tax reductions (par. 35a), which reduce the tax directly. ELSTER's calculation is authoritative.")
    if withheld_soli == 0 and soli > 0:
        warnings.append("No Soli withheld was entered but Soli is due on this income; check the Lohnsteuerbescheinigung.")
    return {"income_tax": tax, "soli": _r(soli), "church_tax": _r(kist), "total_tax": _r(owed),
            "already_paid": _r(paid), "refund": _r(paid - owed),
            "result": "refund" if paid >= owed else "additional payment",
            "note": "Positive refund = money back; the sign flips for an additional payment. Not a promise of any amount.",
            "warnings": warnings}


def zve(year, gross_wages, werbungskosten=0.0, wage_earners=1, joint=False, sonderausgaben=0.0,
        vorsorge_deductible=0.0, other_deductions=0.0, children=0, kindergeld_months=12, tax_free_wages=0.0):
    """Rough taxable income (zvE) from gross wages, plus the Guenstigerpruefung for children.

    gross_wages: taxable gross wages of all earners together (Lohnsteuerbescheinigung, taxable gross wage).
    werbungskosten: all itemised work costs together; the Arbeitnehmer-Pauschbetrag applies per earner, so the
    larger of the itemised total and wage_earners x Pauschbetrag is used (a rough rule if earners differ).
    sonderausgaben: Sonderausgaben other than Vorsorge (donations, church tax paid, ...); the Pauschbetrag applies
    if lower (doubled for joint assessment).
    vorsorge_deductible: the deductible amount of pension, health and care contributions that YOU worked out
    (ELSTER or Steuerberater); this tool does not compute the Vorsorge rules.
    other_deductions: for example Unterhalt or other extraordinary burdens that are deductible.
    children, kindergeld_months: for the Guenstigerpruefung (Kindergeld versus Kinderfreibetrag), per child.
    """
    _non_negative(gross_wages=gross_wages, werbungskosten=werbungskosten, sonderausgaben=sonderausgaben,
                  vorsorge_deductible=vorsorge_deductible, other_deductions=other_deductions,
                  children=children, kindergeld_months=kindergeld_months, tax_free_wages=tax_free_wages)
    if wage_earners < 1 or int(wage_earners) != wage_earners:
        raise ValueError("wage_earners must be a whole number >= 1")
    if kindergeld_months > 12 * max(children, 1):
        raise ValueError("kindergeld_months is the months per child (0 to 12)")
    f = Figures(year)
    pausch = f.get("arbeitnehmer_pauschbetrag") * wage_earners
    wk = max(werbungskosten, pausch)
    sa_p = f.get("sonderausgaben_pauschbetrag") * (2 if joint else 1)
    sa = max(sonderausgaben, sa_p)
    taxable_wages = max(gross_wages - tax_free_wages, 0)
    z = max(0.0, taxable_wages - wk - sa - vorsorge_deductible - other_deductions)
    out = {"werbungskosten_used": _r(wk), "sonderausgaben_used": _r(sa), "zve_before_children": int(z)}
    tax_of = (lambda x: 2 * _tarif(f, int(x) / 2)) if joint else (lambda x: _tarif(f, x))
    out["tax_before_children"] = tax_of(z)
    warnings = []
    if children:
        kf = f.get("kinderfreibetrag_total_per_child") * children
        kg = f.get("kindergeld_monthly_per_child") * kindergeld_months * children
        z_kf = max(0.0, z - kf)
        saving = tax_of(z) - tax_of(z_kf)
        out.update({"kinderfreibetrag_total": kf, "kindergeld_received": kg, "tax_saving_from_freibetrag": saving,
                    "guenstigerpruefung": "Kinderfreibetrag" if saving > kg else "Kindergeld",
                    "zve_with_kinderfreibetrag": int(z_kf), "zve": int(z_kf if saving > kg else z),
                    "kindergeld_addback": kg if saving > kg else 0})
        warnings.append("Guenstigerpruefung is approximate: it ignores Soli and church tax effects, shared custody "
                        "splits and months with different Kindergeld. The Finanzamt does the real check automatically. "
                        "If the Kinderfreibetrag wins, the Kindergeld is added back to the tax: pass 'zve' and "
                        "'kindergeld_addback' to 'calc refund' (--kindergeld-addback).")
    else:
        out["zve"] = int(z)
    warnings.append("Rough estimate, not a tax assessment: Vorsorge is entered by you, and Progressionsvorbehalt, "
                    "Versorgungsfreibetrag and special cases are ignored. Use it to sanity-check ELSTER, not to file.")
    out["warnings"] = f.warnings() + warnings
    return out


def household(year, handwerker_labour=0.0, services_labour=0.0):
    _non_negative(handwerker=handwerker_labour, services=services_labour)
    f = Figures(year)
    rate = f.get("household_rate")
    h = min(handwerker_labour * rate, f.get("handwerker_max_reduction"))
    s = min(services_labour * rate, f.get("household_services_max_reduction"))
    return {"handwerker_reduction": _r(h), "services_reduction": _r(s), "total_tax_reduction": _r(h + s),
            "note": "Direct reduction of tax owed. Labour cost only, paid by bank transfer.",
            "warnings": f.warnings()}
