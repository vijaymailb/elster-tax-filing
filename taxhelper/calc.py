"""Deterministic calculations. No LLM involved. Every result lists figures that are not fully verified."""
import math
from datetime import datetime

from . import laender
from .figures import Figures


def _r(x):
    return round(x + 1e-9, 2)


def _non_negative(**kw):
    for name, v in kw.items():
        if v is None or not math.isfinite(v) or v < 0:
            raise ValueError(f"{name} must be a number >= 0 (got {v})")


def commute(year, km_one_way, days, uses_car=True, employer_benefit=0.0):
    """Entfernungspauschale for office days. employer_benefit: tax-free employer commute benefits (Jobticket,
    travel allowance) shown on the Lohnsteuerbescheinigung; they reduce the deductible amount (par. 9 Abs. 1 Nr. 4
    Satz 5 EStG), so `amount` is the figure to use in the Werbungskosten comparison."""
    _non_negative(km=km_one_way, days=days, employer_benefit=employer_benefit)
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
    warnings = f.warnings()
    amount = max(0.0, total - employer_benefit)
    if employer_benefit and employer_benefit >= total:
        warnings.append("The tax-free employer commute benefit is at least as high as the flat rate, so no commute "
                        "deduction is left. Own ticket costs only count where they exceed the benefit and the flat rate.")
    return {"amount": _r(amount), "flat_rate_before_benefit": _r(total), "employer_benefit": _r(employer_benefit),
            "per_day": _r(per_day), "km_counted": km, "days": days, "note": cap_note, "warnings": warnings}


def _iso_date(name, value):
    """YYYY-MM-DD from 2026-03-16 or 16.03.2026; '' when missing; an unreadable date is an error, never a silent 0."""
    v = str(value or "").strip()
    if not v:
        return ""
    for fmt in ("%Y-%m-%d", "%d.%m.%Y"):
        try:
            return datetime.strptime(v, fmt).date().isoformat()
        except ValueError:
            continue
    raise ValueError(f"{name}: cannot read the date '{v}'. Use YYYY-MM-DD or DD.MM.YYYY.")


def equipment(year, items):
    """Work equipment (Arbeitsmittel) deductible in `year`. items: list of dicts with name, gross (EUR incl. VAT),
    date (YYYY-MM-DD), share (work share 0..1, required: never guessed), optional vat (default 0.19),
    digital (computer hardware or software: one-year useful life), life_years (useful life for other items above the
    GWG limit, from the AfA table).

    Rules applied: net price up to the GWG limit -> full deduction in the purchase year; digital assets -> full
    deduction in the purchase year (BMF letter of 22.02.2022, reported); otherwise straight-line AfA, pro rata by month
    in the first year. Work share 10% or less -> not deductible; between 10% and 90% -> that share only. Every item
    is a borderline claim that needs the receipt and an explanation of the work use.
    """
    f = Figures(year)
    limit = f.get("gwg_limit_net")
    out, total, warnings = [], 0.0, f.warnings()
    for it in items:
        name, gross, share = it.get("name", "item"), float(it["gross"]), it.get("share")
        _non_negative(gross=gross)
        if share is None:
            raise ValueError(f"{name}: work share is required (0 to 1). Never guess it; ask the user.")
        share = float(share)
        if not 0 <= share <= 1:
            raise ValueError(f"{name}: share must be between 0 and 1 (got {share}).")
        vat = float(it.get("vat", 0.19))
        if not 0 <= vat < 1:
            raise ValueError(f"{name}: vat must be a rate such as 0.19 (got {vat}).")
        bought = _iso_date(name, it.get("date"))
        row = {"name": name, "gross": _r(gross), "share": share, "date": bought, "deductible": 0.0}
        y = int(bought[:4]) if bought[:4].isdigit() else None
        net = gross / (1 + vat)
        if y is None:
            row["method"] = "no date"
            row["warning"] = "Purchase date missing; add it from the receipt."
        elif y > int(year):
            row["method"] = "bought after the tax year"
        elif share <= 0.10:
            row["method"] = "mainly private (work share 10% or less): not deductible"
        elif y < int(year) and (net <= limit or it.get("digital")):
            row["method"] = "fully deducted in its purchase year"
        elif net <= limit or it.get("digital"):
            row["method"] = "GWG: full deduction in the purchase year" if net <= limit else \
                            "digital asset: one-year useful life (BMF 22.02.2022, reported)"
            row["deductible"] = _r(gross * share)
        else:
            life = it.get("life_years")
            if life is not None and float(life) <= 0:
                raise ValueError(f"{name}: useful life must be more than 0 years (got {life}).")
            if not life:
                raise ValueError(f"{name}: net price {net:.2f} EUR is above the GWG limit of {limit} EUR; give "
                                 "life_years from the AfA table or mark it digital if it is computer hardware/software.")
            per_year = gross / float(life)
            month = int(bought[5:7]) if bought[5:7].isdigit() else 1
            months = (13 - month) if y == int(year) else 12
            remaining = gross - per_year * max(0, (int(year) - y - 1)) - (per_year * (13 - month) / 12 if y < int(year) else 0)
            amount = min(per_year * months / 12, max(0.0, remaining))
            row["method"] = f"AfA over {life} years, {months} month(s) in {year}"
            row["deductible"] = _r(amount * share)
        if 0.10 < share < 0.90:
            row["note"] = "Mixed use: only the work share counts; keep a note of how you estimated it."
        total += row["deductible"]
        out.append(row)
    warnings.append("Equipment is a borderline claim: keep each receipt and be ready to explain the work use. "
                    "Items the employer provides or reimburses do not count.")
    return {"items": out, "borderline_total": _r(total), "warnings": warnings,
            "note": "Use borderline_total as --borderline-werbungskosten in calc estimate."}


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


def _tax(f, zve, joint=False, wage_replacement=0.0):
    """Tariff tax incl. Splitting and Progressionsvorbehalt (par. 32b EStG): tax-free wage replacement is added only
    to find the average rate (in percent, cut to 4 decimals), which then applies to the zvE."""
    plain = (lambda x: 2 * _tarif(f, int(x) / 2)) if joint else (lambda x: _tarif(f, x))
    x, total = int(zve), int(zve) + int(wage_replacement)
    if not wage_replacement or x <= 0:
        return plain(zve)
    rate = int(plain(total) / total * 1_000_000) / 1_000_000
    return int(x * rate + 1e-9)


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


def unterhalt(year, group=None, country=None, paid=0.0, own_income=0.0, kv_pv_paid=0.0, other_supporters_paid=0.0, months=12):
    """Maintenance for ONE needy relative (par. 33a Abs. 1 EStG). Call once per person (e.g. mother, father).

    paid: amounts actually paid in the year by bank transfer to the recipient's own account (no cash).
    own_income: the recipient's own income and benefits in the year, in EUR (e.g. pension).
    kv_pv_paid: health/care insurance contributions you bore for the recipient (raises the cap).
    months: calendar months in which the conditions were met; the limits shrink by 1/12 per other month (par. 33a Abs. 3).
    own_income then means the income in those months.
    other_supporters_paid: what other people (e.g. siblings) paid the same person; the cap is shared pro rata.
    """
    _non_negative(paid=paid, own_income=own_income, kv_pv_paid=kv_pv_paid, other_supporters_paid=other_supporters_paid)
    if not 0 < months <= 12:
        raise ValueError("months must be 1 to 12")
    looked_up, matched, eu = False, None, False
    if group is None and country is not None and str(country).strip().lower() in ("germany", "deutschland"):
        group, matched = 1, "Deutschland (Germany)"
    if group is None and country is not None:
        group, matched, eu = laender.lookup(country, year)
        looked_up = True
    if group not in (1, 2, 3, 4):
        raise ValueError("group must be 1, 2, 3 or 4 (or pass a known --country)")
    f = Figures(year)
    factor = f.get(f"laendergruppe_{group}_factor")
    cap = math.ceil(f.get("unterhalt_hoechstbetrag") * factor * months / 12 - 1e-9) + kv_pv_paid
    threshold = f.get("unterhalt_eigene_einkuenfte_grenze") * factor * months / 12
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
    warnings.append("Not checked: the limit based on your own net income (Opfergrenze), which applies to parents and other relatives "
                    "outside your household. With a low income or large support the Finanzamt may accept less.")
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
           church_rate=0.0, other_prepaid=0.0, kindergeld_addback=0.0, tax_reduction=0.0,
           surcharge_zve=None, wage_replacement=0.0):
    """Rough estimate of the result of the assessment: tax due minus what was already withheld.

    zve: taxable income (zvE). With joint=True it is the couple's joint taxable income (Splitting).
    church_rate: 0.08 (Bayern, Baden-Wuerttemberg) or 0.09 (other Laender); 0 if no church tax. Church tax is
    computed on the income tax here; it is not deducted from zvE again (enter a zvE that already contains it).
    surcharge_zve: zvE after the Kinderfreibetrag. Soli and church tax are always based on it, even when Kindergeld
    is better for the income tax (par. 3 Abs. 2 SolzG, par. 51a Abs. 2 EStG). None = same as zve (no children).
    wage_replacement: Elterngeld, Kurzarbeitergeld and similar, for the Progressionsvorbehalt.
    Result: positive refund means the Finanzamt pays you, negative means you owe.
    """
    _non_negative(zve=zve, withheld_lohnsteuer=withheld_lohnsteuer, withheld_soli=withheld_soli,
                  withheld_kirchensteuer=withheld_kirchensteuer, church_rate=church_rate, other_prepaid=other_prepaid,
                  kindergeld_addback=kindergeld_addback)
    if church_rate not in (0, 0.08, 0.09):
        raise ValueError("church_rate must be 0, 0.08 or 0.09")
    f = Figures(year)
    _non_negative(tax_reduction=tax_reduction, wage_replacement=wage_replacement)
    base = max(0.0, _tax(f, zve if surcharge_zve is None else surcharge_zve, joint, wage_replacement) - tax_reduction)
    tax = _tax(f, zve, joint, wage_replacement)
    reduction = min(tax_reduction, tax)  # par. 35a reduces the tax itself, at most to 0
    tax -= reduction
    freigrenze = f.get("soli_freigrenze_joint" if joint else "soli_freigrenze_single")
    soli = 0.0 if base <= freigrenze else min(0.055 * base, 0.119 * (base - freigrenze))
    soli = int(soli * 100) / 100  # fractions of a cent are dropped (par. 4 SolzG)
    kist = base * church_rate
    owed = tax + soli + kist + kindergeld_addback
    paid = withheld_lohnsteuer + withheld_soli + withheld_kirchensteuer + other_prepaid
    warnings = f.warnings()
    warnings.append("Estimate only: uses the tariff on the zvE you give. It ignores "
                    "Tarifermaessigungen. Wage replacement (Progressionsvorbehalt), the Kinderfreibetrag and household tax "
                    "reductions (par. 35a) count only if you enter them. ELSTER's calculation is authoritative.")
    if withheld_soli == 0 and soli > 0:
        warnings.append("No Soli withheld was entered but Soli is due on this income; check the Lohnsteuerbescheinigung.")
    return {"income_tax": _r(tax) if reduction else tax, "tax_reduction": _r(reduction), "soli": _r(soli), "church_tax": _r(kist), "total_tax": _r(owed),
            "already_paid": _r(paid), "refund": _r(paid - owed),
            "result": "refund" if paid >= owed else "additional payment",
            "note": "Positive refund = money back; the sign flips for an additional payment. Not a promise of any amount.",
            "warnings": warnings}


def zve(year, gross_wages, werbungskosten=0.0, wage_earners=1, joint=False, sonderausgaben=0.0,
        vorsorge_deductible=0.0, other_deductions=0.0, children=0, kindergeld_months=12, tax_free_wages=0.0,
        spouse_werbungskosten=0.0, wage_replacement=0.0, child_share=1.0, single_parent_relief=0.0, medical_costs=0.0,
        other_income=0.0, union_fees=0.0):
    """Rough taxable income (zvE) from gross wages, plus the Guenstigerpruefung for children.

    gross_wages: taxable gross wages of all earners together (Lohnsteuerbescheinigung, taxable gross wage).
    werbungskosten: itemised work costs of the first earner; spouse_werbungskosten: those of the second earner.
    The Arbeitnehmer-Pauschbetrag applies to each earner separately, so the larger amount is taken per person.
    sonderausgaben: Sonderausgaben other than Vorsorge (donations, church tax paid, ...); the Pauschbetrag applies
    if lower (doubled for joint assessment).
    vorsorge_deductible: the deductible amount of pension, health and care contributions that YOU worked out
    (ELSTER or Steuerberater); this tool does not compute the Vorsorge rules.
    other_deductions: for example Unterhalt or other extraordinary burdens that are deductible.
    wage_replacement: Elterngeld, Kurzarbeitergeld and similar of the person or couple (raises the tax rate only).
    child_share: 1 for a couple filing jointly, 0.5 for a parent filing alone who shares the allowance.
    single_parent_relief: from `family` (par. 24b), deducted before the own burden for medical costs is worked out.
    medical_costs: unreimbursed medical and similar costs (par. 33); only the part above the own burden is deducted.
    other_income: taxable pension and alimony received (from `other_income`), after the flat amount.
    union_fees: from 2026 on top of the Pauschbetrag (par. 9a Satz 3), before that part of the Werbungskosten.
    children, kindergeld_months: for the Guenstigerpruefung (Kindergeld versus Kinderfreibetrag), per child.
    """
    _non_negative(gross_wages=gross_wages, werbungskosten=werbungskosten, sonderausgaben=sonderausgaben,
                  vorsorge_deductible=vorsorge_deductible, other_deductions=other_deductions,
                  children=children, kindergeld_months=kindergeld_months, tax_free_wages=tax_free_wages)
    _non_negative(single_parent_relief=single_parent_relief, medical_costs=medical_costs, other_income=other_income,
                  union_fees=union_fees)
    if joint and single_parent_relief:
        raise ValueError("The single-parent relief does not apply with joint assessment.")
    _non_negative(spouse_werbungskosten=spouse_werbungskosten, wage_replacement=wage_replacement)
    if child_share not in (0.5, 1):
        raise ValueError("child_share must be 1 (both parents' shares) or 0.5 (one parent's share)")
    if wage_earners not in (1, 2):
        raise ValueError("wage_earners must be 1 or 2")
    if wage_earners == 2 and not joint:
        raise ValueError("Two earners need joint assessment; otherwise estimate each person separately.")
    if spouse_werbungskosten and wage_earners != 2:
        raise ValueError("spouse_werbungskosten needs wage_earners=2.")
    if kindergeld_months > 12 * max(children, 1):
        raise ValueError("kindergeld_months is the months per child (0 to 12)")
    f = Figures(year)
    pausch = f.get("arbeitnehmer_pauschbetrag")
    on_top = union_fees if f.get("union_fees_on_top") else 0.0
    wk = max(werbungskosten + union_fees - on_top, pausch) + on_top + (max(spouse_werbungskosten, pausch) if wage_earners == 2 else 0)
    sa_p = f.get("sonderausgaben_pauschbetrag") * (2 if joint else 1)
    sa = max(sonderausgaben, sa_p)
    taxable_wages = max(gross_wages - tax_free_wages, 0)
    income = max(0.0, max(0.0, taxable_wages - wk) + other_income - single_parent_relief)  # Gesamtbetrag der Einkuenfte
    med = medical(year, medical_costs, income, joint=joint, children=children) if medical_costs else None
    z = max(0.0, income - sa - vorsorge_deductible - other_deductions - (med["deductible"] if med else 0))
    out = {"werbungskosten_used": _r(wk), "sonderausgaben_used": _r(sa), "zve_before_children": int(z)}
    if med:
        out["medical_deductible"], out["medical_own_burden"] = med["deductible"], med["own_burden"]
    tax_of = lambda x: _tax(f, x, joint, wage_replacement)  # noqa: E731
    out["tax_before_children"] = tax_of(z)
    warnings = []
    if children:
        kf = f.get("kinderfreibetrag_total_per_child") * children * child_share
        kg = f.get("kindergeld_monthly_per_child") * kindergeld_months * children * child_share
        z_kf = max(0.0, z - kf)
        saving = tax_of(z) - tax_of(z_kf)
        out.update({"kinderfreibetrag_total": kf, "kindergeld_received": kg, "tax_saving_from_freibetrag": saving,
                    "guenstigerpruefung": "Kinderfreibetrag" if saving > kg else "Kindergeld",
                    "zve_with_kinderfreibetrag": int(z_kf), "zve": int(z_kf if saving > kg else z),
                    "kindergeld_addback": kg if saving > kg else 0})
        warnings.append("Guenstigerpruefung is approximate: it ignores Soli and church tax effects and "
                        "months with different Kindergeld. The Finanzamt does the real check automatically. "
                        "If the Kinderfreibetrag wins, the Kindergeld is added back to the tax: pass 'zve' and "
                        "'kindergeld_addback' to 'calc refund' (--kindergeld-addback).")
    else:
        out["zve"] = int(z)
    warnings.append("Rough estimate, not a tax assessment: Vorsorge is entered by you, and "
                    "Versorgungsfreibetrag and special cases are ignored. Use it to sanity-check ELSTER, not to file.")
    out["warnings"] = f.warnings() + warnings
    return out


def vorsorge(year, rv_employee=0.0, rv_employer=0.0, kv_total=0.0, kv_employer=0.0, pv_total=0.0, pv_employer=0.0,
             alv=0.0, other_sonstige=0.0, employer_subsidy_persons=1, other_persons=0, statutory_kv=True):
    """Deductible Vorsorgeaufwendungen (Sonderausgaben, par. 10 EStG) from the Lohnsteuerbescheinigung lines.

    rv_employee / rv_employer: employee and employer share of statutory pension insurance.
    kv_total / pv_total: the certificate's "Arbeitnehmerbeitraege" line for health / care insurance. Voluntarily
    insured (an employer subsidy is shown): that line is the total contribution, and kv_employer / pv_employer are the
    tax-free subsidies. Compulsorily insured: the line is the employee share and kv_employer / pv_employer stay 0.
    Both cases give the right result with the formula below. alv: unemployment insurance. other_sonstige: other
    premiums (liability, accident, risk life, disability).
    employer_subsidy_persons / other_persons: persons whose cap for Nr. 3 and 3a is 1,900 (employer subsidy) or 2,800.
    Reading of the statute (unverified application): RV 100% of employee plus employer share minus the employer
    share; KV total reduced by 4% (Krankengeld) minus the employer subsidy; PV total minus the employer subsidy;
    ALV and other premiums only count if KV and PV stay below the cap. ELSTER's calculation is authoritative.
    """
    _non_negative(rv_employee=rv_employee, rv_employer=rv_employer, kv_total=kv_total, kv_employer=kv_employer,
                  pv_total=pv_total, pv_employer=pv_employer, alv=alv, other_sonstige=other_sonstige,
                  employer_subsidy_persons=employer_subsidy_persons, other_persons=other_persons)
    f = Figures(year)
    share = f.get("rv_deductible_share")
    rv = max(0.0, (rv_employee + rv_employer) * share - rv_employer)
    reduction = f.get("kv_krankengeld_reduction") if statutory_kv else 0.0
    kv = max(0.0, kv_total * (1 - reduction) - kv_employer)
    pv = max(0.0, pv_total - pv_employer)
    basic = kv + pv
    cap = f.get("vorsorge_cap_with_subsidy") * employer_subsidy_persons + f.get("vorsorge_cap_without_subsidy") * other_persons
    extra_pool = alv + other_sonstige
    nr3_and_3a = max(basic, min(basic + extra_pool, cap)) if cap else basic
    total = rv + nr3_and_3a
    warnings = f.warnings()
    if kv_employer and kv_total and kv_total < 1.5 * kv_employer:
        warnings.append("kv_total looks like the employee share only (less than 1.5 times the employer subsidy). "
                        "If the certificate line holds total contributions, use that; check the line label.")
    if pv_employer and pv_total and pv_total < 1.5 * pv_employer:
        warnings.append("pv_total looks like the employee share only; use total contributions including the employer share.")
    warnings.append("The pension deduction is limited by the Hoechstbetrag in par. 10 Abs. 3 EStG (not applied here; "
                    "far above typical employee amounts). ELSTER's Anlage Vorsorgeaufwand is authoritative.")
    return {"rv_deductible": _r(rv), "kv_deductible": _r(kv), "pv_deductible": _r(pv),
            "basic_kv_pv": _r(basic), "cap_nr3_3a": cap, "alv_and_other_counted": _r(nr3_and_3a - basic),
            "total_deductible": _r(total), "warnings": warnings,
            "note": "Estimate of the Sonderausgaben deduction for Vorsorge, not a refund amount."}


def kap(year, interest, withheld_tax=None, joint=False, allowance_used=0.0, church_rate=0.0):
    """Capital income already taxed by a German bank (Abgeltungsteuer) versus declaring it in Anlage KAP.

    interest: total gross capital income of the person or couple. withheld_tax: tax, Soli and church tax the bank
    withheld in total; if None it is estimated as if no Freistellungsauftrag had been given.
    allowance_used: Sparer-Pauschbetrag already used up through a Freistellungsauftrag.
    Declaring it (par. 32d Abs. 4 EStG) can refund tax withheld above what is due after the Sparer-Pauschbetrag.
    """
    _non_negative(interest=interest, allowance_used=allowance_used, church_rate=church_rate)
    if church_rate not in (0, 0.08, 0.09):
        raise ValueError("church_rate must be 0, 0.08 or 0.09")
    f = Figures(year)
    allowance = f.get("sparer_pauschbetrag_joint" if joint else "sparer_pauschbetrag_single")
    remaining = max(0.0, allowance - allowance_used)
    taxable = max(0.0, interest - remaining)
    rate = f.get("kapitalertragsteuer_rate")
    soli = f.get("soli_rate")
    # With church tax the flat tax reduces to 25 / (4 + k) * 4 ... the statute formula: e - 4q / (4 + k).
    if church_rate:
        tax = taxable * 0.25 / (1 + 0.25 * church_rate)
    else:
        tax = taxable * rate
    due = tax + tax * soli + tax * church_rate
    if withheld_tax is None:
        w_tax = interest * rate if not church_rate else interest * 0.25 / (1 + 0.25 * church_rate)
        withheld = w_tax * (1 + soli + church_rate)
        assumed = True
    else:
        _non_negative(withheld_tax=withheld_tax)
        withheld, assumed = withheld_tax, False
    refund = withheld - due
    warnings = f.warnings()
    if assumed:
        warnings.append("Withheld tax is assumed (no Freistellungsauftrag, no church tax unless given). Use the figure "
                        "from the bank's Steuerbescheinigung.")
    warnings.append("The Guenstigerpruefung (par. 32d Abs. 6 EStG) only helps if your personal tax rate is below 25%; "
                    "it is not computed here. Foreign tax and losses are not handled.")
    return {"interest": _r(interest), "sparer_pauschbetrag": allowance, "allowance_remaining": _r(remaining),
            "taxable_capital_income": _r(taxable), "tax_due_incl_soli": _r(due), "tax_withheld": _r(withheld),
            "refund_from_declaring": _r(refund), "result": "refund" if refund >= 0 else "additional payment",
            "warnings": warnings,
            "note": "Estimate for the Anlage KAP check (par. 32d Abs. 4 EStG). The bank's certificate decides."}


def estimate(year, gross_wages, joint=False, wage_earners=1, certain_werbungskosten=0.0, borderline_werbungskosten=0.0,
             sonderausgaben=0.0, vorsorge_deductible=0.0, other_deductions=0.0, children=0, kindergeld_months=12,
             tax_free_wages=0.0, withheld_lohnsteuer=0.0, withheld_soli=0.0, withheld_kirchensteuer=0.0,
             church_rate=0.0, other_prepaid=0.0, kap_interest=0.0, kap_withheld=None, kap_allowance_used=0.0,
             spouse_werbungskosten=0.0, tax_reduction=0.0, wage_replacement=0.0, child_share=1.0,
             single_parent_relief=0.0, medical_costs=0.0, other_income=0.0, union_fees=0.0):
    """Two scenarios in one call: only certain deductions versus certain plus borderline ones.

    Runs zve, the Kindergeld versus Kinderfreibetrag check and the refund for each scenario and adds the optional
    Anlage KAP refund. The result is a range, not a promise.
    """
    out = {}
    for name, wk in (("certain_only", certain_werbungskosten),
                     ("with_borderline", certain_werbungskosten + borderline_werbungskosten),
                     ("_plus_100", certain_werbungskosten + borderline_werbungskosten + 100)):
        z = zve(year, gross_wages, werbungskosten=wk, wage_earners=wage_earners, joint=joint,
                sonderausgaben=sonderausgaben, vorsorge_deductible=vorsorge_deductible, other_deductions=other_deductions,
                children=children, kindergeld_months=kindergeld_months, tax_free_wages=tax_free_wages,
                spouse_werbungskosten=spouse_werbungskosten, wage_replacement=wage_replacement, child_share=child_share,
                single_parent_relief=single_parent_relief, medical_costs=medical_costs,
                other_income=other_income, union_fees=union_fees)
        r = refund(year, z["zve"], joint=joint, withheld_lohnsteuer=withheld_lohnsteuer, withheld_soli=withheld_soli,
                   withheld_kirchensteuer=withheld_kirchensteuer, church_rate=church_rate, other_prepaid=other_prepaid,
                   kindergeld_addback=z.get("kindergeld_addback", 0), tax_reduction=tax_reduction,
                   surcharge_zve=z.get("zve_with_kinderfreibetrag"), wage_replacement=wage_replacement)
        out[name] = {"werbungskosten_used": z["werbungskosten_used"], "zve": z["zve"], "income_tax": r["income_tax"],
                     "soli": r["soli"], "church_tax": r["church_tax"], "refund": r["refund"], "guenstigerpruefung": z.get("guenstigerpruefung")}
        for k in ("medical_deductible", "medical_own_burden"):
            if k in z:
                out[name][k] = z[k]
        warnings = out.setdefault("warnings", [])
        for w in z["warnings"] + r["warnings"]:
            if w not in warnings:
                warnings.append(w)
    plus = out.pop("_plus_100")
    # marginal effect of 100 EUR more deductions (only where itemised costs exceed the Pauschbetrag)
    out["refund_per_100_eur"] = _r(plus["refund"] - out["with_borderline"]["refund"])
    if kap_interest:
        k = kap(year, kap_interest, withheld_tax=kap_withheld, joint=joint, allowance_used=kap_allowance_used,
                church_rate=church_rate)
        out["kap"] = {k_: k[k_] for k_ in ("interest", "tax_withheld", "tax_due_incl_soli", "refund_from_declaring")}
        for w in k["warnings"]:
            if w not in out["warnings"]:
                out["warnings"].append(w)
    lo = min(out["certain_only"]["refund"], out["with_borderline"]["refund"])
    hi = max(out["certain_only"]["refund"], out["with_borderline"]["refund"])
    out["refund_range"] = [lo, hi]
    if lo < 0 and lo > -300:
        out["warnings"].append(
            "A small additional payment on the wage part is normal here: payroll already applied the "
            f"Arbeitnehmer-Pauschbetrag ({Figures(year).get('arbeitnehmer_pauschbetrag')} EUR) and estimated insurance "
            "with a flat formula, so work costs only slightly above the Pauschbetrag can leave a few euros to pay.")
    out["note"] = ("Rough range of refund (positive) or additional payment (negative) for the wage tax return only; "
                   "KAP refund is separate. Not a promise; ELSTER's calculation decides.")
    return out


def household(year, handwerker_labour=0.0, services_labour=0.0, minijob=0.0):
    _non_negative(handwerker=handwerker_labour, services=services_labour, minijob=minijob)
    f = Figures(year)
    rate = f.get("household_rate")
    h = min(handwerker_labour * rate, f.get("handwerker_max_reduction"))
    s = min(services_labour * rate, f.get("household_services_max_reduction"))
    m = min(minijob * rate, f.get("household_minijob_max_reduction"))
    return {"handwerker_reduction": _r(h), "services_reduction": _r(s), "minijob_reduction": _r(m),
            "total_tax_reduction": _r(h + s + m),
            "note": "Direct reduction of tax owed. Labour cost only, paid by bank transfer.",
            "warnings": f.warnings()}


def family(year, single_parent=False, children=0, months=12, childcare=(), school_fees=()):
    """Single-parent relief (par. 24b), childcare (par. 10 Abs. 1 Nr. 5) and school fees (Nr. 9 EStG).

    childcare / school_fees: yearly cost per child in EUR, without reimbursements, meals or lessons.
    """
    _non_negative(children=children, months=months, **{f"childcare_{i}": c for i, c in enumerate(childcare)},
                  **{f"school_{i}": c for i, c in enumerate(school_fees)})
    if months > 12:
        raise ValueError("months must be 0 to 12")
    f, relief = Figures(year), 0.0
    warnings = []
    if single_parent:
        if children < 1:
            raise ValueError("The single-parent relief needs at least one child in the household.")
        relief = (f.get("single_parent_relief") + (children - 1) * f.get("single_parent_relief_extra_child")) * months / 12
        warnings.append("Single-parent relief: only if no other adult shares your household (exception: your own child you "
                        "still get Kindergeld for) and the child is registered with you.")
    care = [min(c * f.get("childcare_rate"), f.get("childcare_max")) for c in childcare]
    school = [min(c * f.get("school_fee_rate"), f.get("school_fee_max")) for c in school_fees]
    if care:
        warnings.append("Childcare: child under 14 in your household, invoice and bank transfer; not for lessons, sport or "
                        "meals. Unmarried or separated parents each claim what they paid, up to one maximum per child together.")
    if school:
        warnings.append("School fees: recognised private school in the EU/EEA or a German school abroad; not for boarding, "
                        "care or meals. The maximum applies once per child for both parents.")
    return {"single_parent_relief": _r(relief), "childcare_deductible": _r(sum(care)), "childcare_per_child": [_r(c) for c in care],
            "school_fees_deductible": _r(sum(school)), "sonderausgaben_total": _r(sum(care) + sum(school)),
            "warnings": f.warnings() + warnings}


def medical(year, costs, income, joint=False, children=0):
    """Medical and similar costs (par. 33 EStG): the part above the own burden (zumutbare Belastung) is deductible.

    income: Gesamtbetrag der Einkuenfte (for employees roughly gross minus Werbungskosten minus single-parent relief).
    The percentage of each step applies only to the income inside that step.
    """
    _non_negative(costs=costs, income=income, children=children)
    f = Figures(year)
    row = "children_3" if children >= 3 else "children_1_2" if children else "splitting" if joint else "single"
    s1, s2 = f.get("burden_step_1"), f.get("burden_step_2")
    burden = (min(income, s1) * f.get(f"burden_{row}_1") + max(0.0, min(income, s2) - s1) * f.get(f"burden_{row}_2")
              + max(0.0, income - s2) * f.get(f"burden_{row}_3"))
    burden = int(burden + 1e-9)
    return {"costs": _r(costs), "own_burden": burden, "deductible": _r(max(0.0, costs - burden)),
            "warnings": f.warnings() + ["Only necessary costs you paid yourself, after insurance refunds. Medicines need a "
                                        "prescription; some treatments need a medical certificate from before the treatment."]}


def disability(year, people=(), care=()):
    """Allowances of par. 33b EStG. people: dicts with name, degree (20 to 100) or helpless, share (1; 0.5 for one parent
    of a child), travel (none, general, severe: flat rate of par. 33 Abs. 2a). care: dicts with name, grade, caregivers."""
    f, rows, total, travel_total = Figures(year), [], 0.0, 0.0
    for p in people:
        name, share = p.get("name", "person"), float(p.get("share", 1))
        degree = int(p.get("degree", 0))
        if not 0 < share <= 1 or not 0 <= degree <= 100:
            raise ValueError(f"{name}: degree must be 0 to 100 and share more than 0 up to 1.")
        if p.get("helpless"):
            amount = f.get("disability_helpless")
        else:
            amount = f.get(f"disability_{degree // 10 * 10}") if degree >= 20 else 0
        kind = str(p.get("travel", "none")).lower()
        if kind not in ("none", "general", "severe"):
            raise ValueError(f"{name}: travel must be none, general or severe.")
        travel = 0 if kind == "none" else f.get(f"disability_travel_{kind}")
        rows.append({"name": name, "allowance": _r(amount * share), "travel_flat_rate": _r(travel * share)})
        total += amount * share
        travel_total += travel * share
    for c in care:
        grade, carers = int(c.get("grade", 0)), int(c.get("caregivers", 1))
        if not 1 <= grade <= 5 or carers < 1:
            raise ValueError("care needs grade 1 to 5 and caregivers of at least 1.")
        amount = 0 if grade == 1 else f.get("care_grade_4_5" if grade >= 4 else f"care_grade_{grade}")
        rows.append({"name": f"care of {c.get('name', 'person')}", "allowance": _r(amount / carers), "travel_flat_rate": 0.0})
        total += amount / carers
    return {"rows": rows, "allowance_total": _r(total), "travel_flat_rate_total": _r(travel_total),
            "warnings": f.warnings() + [
                "The allowances replace single receipts for the same everyday help and care. travel=general: degree 80, or 70 with "
                "mark G; travel=severe: mark aG, Bl, TBl or H. The travel flat rate counts as medical costs (own burden applies).",
                "Care allowance: you care in person, at your or their home in the EU/EEA, and receive no payment for it."]}


def _meal_rates(f, abroad, full_days, partial_days, full_rate, partial_rate):
    if abroad and ((full_days and full_rate is None) or (partial_days and partial_rate is None)):
        raise ValueError("Meal days abroad need full_rate and partial_rate of the country from the yearly BMF list.")
    _non_negative(full_rate=full_rate or 0, partial_rate=partial_rate or 0)
    return (f.get("meal_full_day") if full_rate is None else full_rate,
            f.get("meal_partial_day") if partial_rate is None else partial_rate)


def business_trip(year, km=0, own_car=True, tickets=0.0, lodging=0.0, full_days=0, partial_days=0, breakfasts=0,
                  mains=0, other=0.0, reimbursed=0.0, abroad=False, full_rate=None, partial_rate=None):
    """Work trips away from home and the first workplace (par. 9 Abs. 1 Nr. 4a, 5a and Abs. 4a EStG).

    km: all kilometres driven (there and back) with your own vehicle; full_days: 24 hours away; partial_days: arrival,
    departure or more than 8 hours; breakfasts / mains: meals the employer provided; reimbursed: tax-free payments.
    """
    _non_negative(km=km, tickets=tickets, lodging=lodging, full_days=full_days, partial_days=partial_days,
                  breakfasts=breakfasts, mains=mains, other=other, reimbursed=reimbursed)
    if full_days + partial_days > 366:
        raise ValueError("business trip: more days than the year has.")
    f = Figures(year)
    full_rate, partial_rate = _meal_rates(f, abroad, full_days, partial_days, full_rate, partial_rate)
    travel = km * f.get("trip_km_car" if own_car else "trip_km_other") + tickets
    cut = full_rate * (breakfasts * f.get("meal_cut_breakfast") + mains * f.get("meal_cut_main"))
    meals = max(0.0, full_days * full_rate + partial_days * partial_rate - cut)
    total = max(0.0, travel + lodging + meals + other - reimbursed)
    return {"travel": _r(travel), "lodging": _r(lodging), "meals": _r(meals), "other": _r(other),
            "reimbursed": _r(reimbursed), "deductible": _r(total), "warnings": f.warnings() + [
                "Business trips: keep a log (date, place, reason, hours) and receipts. Meal rates end after three months at the "
                "same place. Trips with a company car or paid by the employer do not count. These days are not office days."]}


def alimony(year, paid, insurance=0.0):
    """Alimony to a divorced or permanently separated spouse (par. 10 Abs. 1a Nr. 1 EStG), a Sonderausgabe."""
    _non_negative(paid=paid, insurance=insurance)
    f = Figures(year)
    total = min(paid, f.get("alimony_max")) + insurance
    return {"deductible": _r(total), "warnings": f.warnings() + [
        "Alimony: only for a divorced or separated spouse, not for children, and only if they agree on Anlage U; they then pay "
        "tax on it. insurance is their basic health and care insurance you paid in addition. Without agreement look at `calc unterhalt`."]}


def training(year, costs):
    """First vocational training or first degree (par. 10 Abs. 1 Nr. 7 EStG): costs per person, one amount each."""
    _non_negative(**{f"costs_{i}": c for i, c in enumerate(costs)})
    f = Figures(year)
    return {"deductible": _r(sum(min(c, f.get("training_max")) for c in costs)), "warnings": f.warnings() + [
        "First training or degree without an employment contract only. A second training, a master's degree after a bachelor's or "
        "a paid apprenticeship counts as Werbungskosten without this limit: enter it as other_werbungskosten."]}


def other_income(year, pensions=(), alimony_received=0.0):
    """Taxable part of state pensions (par. 22 Nr. 1) and alimony received (Nr. 1a), minus 102 EUR per person.

    pensions: dicts with amount (gross per year), start (year), allowance (tax-free amount in EUR from the last
    Steuerbescheid), kv_pv (own health and care contributions), owner (me or spouse).
    """
    _non_negative(alimony_received=alimony_received)
    f, rows, kv = Figures(year), [], 0.0
    income = {"me": alimony_received, "spouse": 0.0}
    for p in pensions:
        amount, start, allowance = p["amount"], int(p["start"]), p.get("allowance")
        owner = str(p.get("owner", "me")).lower()
        _non_negative(amount=amount, allowance=allowance or 0, kv_pv=p.get("kv_pv", 0.0))
        if owner not in income:
            raise ValueError("pension: owner must be me or spouse.")
        if start > int(year):
            raise ValueError(f"pension: start {start} is after the tax year {year}.")
        if allowance is None:
            if start < int(year) - 1:
                raise ValueError("pension: a pension that started before last year needs allowance=, the tax-free amount "
                                 "(steuerfreier Teil der Rente) from your last Steuerbescheid.")
            allowance = amount * (1 - f.get(f"pension_share_{start}"))
        taxable = max(0.0, amount - allowance)
        income[owner] += taxable
        kv += p.get("kv_pv", 0.0)
        rows.append({"name": p.get("name", "state pension"), "amount": _r(amount), "tax_free": _r(min(amount, allowance)),
                     "taxable": _r(taxable)})
    flat = f.get("pension_costs_pauschbetrag")
    total = sum(max(0.0, x - flat) for x in income.values())
    return {"rows": rows, "alimony_received": _r(alimony_received), "taxable_total": _r(total), "insurance": _r(kv),
            "warnings": f.warnings() + [
                "Only the statutory pension (gesetzliche Rente, also Ruerup and professional schemes taxed the same way). Not covered: "
                "company and civil-service pensions, Riester, private annuities, pensions from abroad and the relief for people "
                "over 64 (Altersentlastungsbetrag)."]}


def second_home(year, months, rent, trips=0, km=0, meal_full_days=0, meal_partial_days=0, other=0.0, reimbursed=0.0,
                abroad=False, full_rate=None, partial_rate=None):
    """Second household for work (doppelte Haushaltsfuehrung, par. 9 Abs. 1 Nr. 5 EStG).

    rent: per month including utilities; trips: trips home (at most one per week); km: one way between both homes;
    abroad: from 2026 at most 2,000 EUR per month, before that the necessary actual costs without a fixed limit;
    full_rate / partial_rate: meal rates of the country from the BMF list (needed for meal days abroad).
    meal days only in the first three months; other: furniture and moving costs; reimbursed: tax-free employer payments.
    """
    _non_negative(months=months, rent=rent, trips=trips, km=km, meal_full_days=meal_full_days,
                  meal_partial_days=meal_partial_days, other=other, reimbursed=reimbursed)
    if months > 12:
        raise ValueError("second home: months must be 0 to 12")
    if trips > round(months * 53 / 12 + 0.49):
        raise ValueError(f"second home: {trips:g} trips in {months:g} months is more than one per week.")
    if meal_full_days + meal_partial_days > 92:
        raise ValueError("second home: meal days count only in the first three months (at most 92 days).")
    f = Figures(year)
    cap = f.get("second_home_rent_max_month_abroad" if abroad else "second_home_rent_max_month")
    rent_ok = (min(rent, cap) if cap else rent) * months
    full_rate, partial_rate = _meal_rates(f, abroad, meal_full_days, meal_partial_days, full_rate, partial_rate)
    t, whole = f.get("commute_threshold_km"), int(km)
    travel = trips * (min(whole, t) * f.get("commute_rate_first_km") + max(whole - t, 0) * f.get("commute_rate_beyond_km"))
    meals = meal_full_days * full_rate + meal_partial_days * partial_rate
    total = max(0.0, rent_ok + travel + meals + other - reimbursed)
    return {"rent": _r(rent_ok), "trips_home": _r(travel), "meals": _r(meals), "other": _r(other),
            "reimbursed": _r(reimbursed), "deductible": _r(total), "warnings": f.warnings() + [
                "Second household: you need your own main home elsewhere where you share the living costs, and a work reason for "
                "the second one. Trips by company car do not count; for flights enter the ticket cost under other instead of km. "
                "Abroad: before 2026 only necessary costs count, and work abroad can be taxed there: ask a professional. For the commute enter the distance from the home you travel to work from."]}


def child_away(year, children=()):
    """Adult child in training who lives away from home and still gets Kindergeld (par. 33a Abs. 2 EStG).

    children: dicts with months (default 12) and share (1 for a couple filing jointly, 0.5 for one parent)."""
    f, total = Figures(year), 0.0
    for c in children:
        months, share = c.get("months", 12), c.get("share", 1)
        if not 0 < months <= 12 or not 0 < share <= 1:
            raise ValueError("child_away: months must be 1 to 12 and share more than 0 up to 1.")
        total += math.ceil(f.get("child_away_training") * months / 12 - 1e-9) * share
    return {"deductible": _r(total), "warnings": f.warnings()}
