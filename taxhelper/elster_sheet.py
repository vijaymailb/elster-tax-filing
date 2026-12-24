"""ELSTER entry sheet: what to type into which form, built from the same calculation as `summary`.

ELSTER asks for raw facts (days, km, amounts) and does the arithmetic itself, so the sheet lists inputs, not the
computed deductions. Line numbers change every year and are not given; the ELSTER labels below are a guide only.
"""
from pathlib import Path

from . import summary


def _eur(x):
    return f"{x:,.2f} EUR"


def build(s):
    inp, d, w = s["inputs"], s["documents"], s["werbungskosten"]
    y = s["year"]
    L = [f"# ELSTER entry sheet, tax year {y} (generated, do not edit; private)", "",
         "Tick each line off while you type it into ELSTER (Mein ELSTER > Formulare > Einkommensteuer > "
         f"Einkommensteuererklaerung {y}). Labels and line numbers change every year: if a label differs, use "
         "ELSTER's own help text. Type Steuer-ID, IBAN and address only into ELSTER, never into chat.", "",
         "Before you start: use 'Belegabruf' (pre-filled data) and compare every pre-filled amount with the lines "
         "below; documents win over typed answers.", ""]

    L += ["## Hauptvordruck (main form)",
          "- [ ] Personal data for you" + (" and your spouse" if inp.get("joint") else "") + " (type in ELSTER)",
          ("- [ ] Veranlagungsart: Zusammenveranlagung (joint assessment)" if inp.get("joint")
           else "- [ ] Veranlagungsart: Einzelveranlagung"),
          "- [ ] Bankverbindung for the refund (type in ELSTER only)", ""]

    L += ["## Anlage N (wage income) - one per person with wages",
          f"- [ ] Bruttoarbeitslohn: {_eur(d['gross'])} (pre-filled from the Lohnsteuerbescheinigung; compare)"]
    if "lohnsteuer" in d:
        L.append(f"- [ ] Lohnsteuer: {_eur(d['lohnsteuer'])}; Soli: {_eur(d.get('soli', 0))}; "
                 f"Kirchensteuer: {_eur(d.get('kirchensteuer', 0))} (pre-filled; compare)")
    if d.get("certificates"):
        L.append(f"- [ ] The amounts above are the total of {d['certificates']} certificates; ELSTER needs each one separately")
    if inp.get("wage_replacement"):
        L.append(f"- [ ] Lohnersatzleistungen (Elterngeld, Kurzarbeitergeld and similar): {_eur(inp['wage_replacement'])}; "
                 "Kurzarbeitergeld goes into Anlage N, other benefits into the Hauptvordruck (often pre-filled)")
    c = w.get("commute")
    if c:
        L += [f"- [ ] Wege zwischen Wohnung und erster Taetigkeitsstaette: {c['days']} Arbeitstage, "
              f"{c['km_counted']} km einfache Entfernung (full km, shortest road route)",
              "- [ ] Verkehrsmittel: " + ({True: "own car", False: "public transport or other (no own car)"}
                                          .get(inp.get("uses_car"), "state what you used (not given in inputs.md)"))]
        if c["employer_benefit"]:
            L.append(f"- [ ] Steuerfreie Arbeitgeberleistungen fuer Fahrten (Jobticket): {_eur(c['employer_benefit'])} "
                     "(usually pre-filled from the certificate; ELSTER subtracts it, do not subtract it yourself)")
    h = w.get("homeoffice")
    if h:
        from .figures import Figures
        cap = Figures(y).get("homeoffice_max_days")
        L.append(f"- [ ] Tagespauschale (home office): {h['days']} days (at most {cap} count)")
    eq = w.get("equipment")
    if eq:
        for it in eq["items"]:
            if it["deductible"]:
                L.append(f"- [ ] Arbeitsmittel: {it['name']}, bought {it['date']}, {_eur(it['deductible'])} "
                         f"({it['method']}; keep the receipt and a note on the work use)")
    if w.get("filing_costs"):
        L.append(f"- [ ] Weitere Werbungskosten: Steuerberatungskosten / tax software {_eur(w['filing_costs'])} "
                 f"(paid in {y}; keep the invoice)")
    if w.get("account_fees"):
        L.append(f"- [ ] Weitere Werbungskosten: Kontofuehrungsgebuehren {_eur(w['account_fees'])} (flat amount)")
    for h in w["second_homes"]:
        x = h["inputs"]
        L.append(f"- [ ] Doppelte Haushaltsfuehrung ({h['name']}): {x['months']:g} months, rent {_eur(x['rent'])} per month, "
                 f"{x.get('trips', 0):g} trips home of {x.get('km', 0):g} km, meal days {x.get('meal_full_days', 0):g} full and "
                 f"{x.get('meal_partial_days', 0):g} partial, other {_eur(x.get('other', 0))}, reimbursed {_eur(x.get('reimbursed', 0))}")
    for t in w["business_trips"]:
        L.append(f"- [ ] Reisekosten ({t['name']}): travel {_eur(t['travel'])}, lodging {_eur(t['lodging'])}, meals {_eur(t['meals'])}, "
                 f"other {_eur(t['other'])}; reimbursed by the employer {_eur(t['reimbursed'])}")
    if w["union_fees"]:
        L.append(f"- [ ] Beitraege zu Berufsverbaenden (union fees): {_eur(w['union_fees'])}")
    if w.get("other_certain"):
        L.append(f"- [ ] Other work costs: {_eur(w['other_certain'])} (one line per cost, with proof)")
    L.append("")
    if inp.get("spouse_gross"):
        L += ["## Anlage N for your spouse",
              f"- [ ] Bruttoarbeitslohn: {_eur(inp['spouse_gross'])} (compare with the spouse's Lohnsteuerbescheinigung)",
              f"- [ ] Lohnsteuer: {_eur(inp.get('spouse_lohnsteuer', 0))}; Soli: {_eur(inp.get('spouse_soli', 0))}; "
              f"Kirchensteuer: {_eur(inp.get('spouse_kirchensteuer', 0))}",
              ("- [ ] Werbungskosten of the spouse: " + (f"{_eur(inp['spouse_werbungskosten'])} in total, one line per cost"
                                                         if inp.get("spouse_werbungskosten") else "none given; the Pauschbetrag applies automatically")),
              "- [ ] Anlage Vorsorgeaufwand also needs the spouse's insurance contributions", ""]

    vk = ("rv_employee", "kv_total", "pv_total")
    if any(k in d for k in vk):
        L += ["## Anlage Vorsorgeaufwand (insurance) - usually pre-filled",
              f"- [ ] Rentenversicherung: employee {_eur(d.get('rv_employee', 0))}, employer {_eur(d.get('rv_employer', 0))}",
              f"- [ ] Krankenversicherung: {_eur(d.get('kv_total', 0))}, employer subsidy {_eur(d.get('kv_employer', 0))}",
              f"- [ ] Pflegeversicherung: {_eur(d.get('pv_total', 0))}, employer subsidy {_eur(d.get('pv_employer', 0))}",
              f"- [ ] Arbeitslosenversicherung: {_eur(d.get('alv', 0))}",
              "- [ ] Other insurance (liability, accident, term life) only if you pay any", ""]

    n = int(inp.get("children", 0) or 0)
    if n:
        L += [f"## Anlage Kind - one per child ({n})",
              f"- [ ] Each child: name, birth date, Steuer-ID of the child (type in ELSTER), months in your household, "
              f"Kindergeld months ({inp.get('kindergeld_months', 12)})",
              "- [ ] The Finanzamt compares Kindergeld with the Kinderfreibetrag itself; nothing to calculate"]
        if inp.get("single_parent"):
            L.append(f"- [ ] Entlastungsbetrag fuer Alleinerziehende: child registered with you, "
                     f"{inp.get('single_parent_months', 12):g} months, no other adult in the household")
        L += [f"- [ ] Freibetrag for a child in training away from home, {c['name']}: {c.get('months', 12):g} months" for c in inp["child_away"]]
        L += [f"- [ ] Kinderbetreuungskosten, {c.get('name', 'child')}: {_eur(c['costs'])} (full cost; ELSTER works out the share)"
              for c in inp["childcare"]]
        L += [f"- [ ] Schulgeld, {c.get('name', 'child')}: {_eur(c['costs'])} (full amount without boarding, care and meals)"
              for c in inp["school_fees"]]
        L.append("")

    if inp.get("kap_interest"):
        L += ["## Anlage KAP (capital income at a German bank)",
              "- [ ] Tick the request to review the tax withheld (Antrag auf Ueberpruefung des Steuereinbehalts; label may differ)",
              f"- [ ] Kapitalertraege: about {_eur(inp['kap_interest'])} - take the exact figures from the bank's "
              "Steuerbescheinigung",
              "- [ ] Einbehaltene Kapitalertragsteuer, Soli (and church tax) as on the Steuerbescheinigung",
              ("- [ ] Sparer-Pauschbetrag already used via Freistellungsauftrag: "
               + (_eur(inp["kap_allowance_used"]) if "kap_allowance_used" in inp else "as on the Steuerbescheinigung")),
              ""]
    if inp.get("sonderausgaben"):
        L += ["## Sonderausgaben", f"- [ ] Donations, church tax paid and similar: {_eur(inp['sonderausgaben'])} "
              "(one line per item, with receipts)", ""]

    if inp["pension"]:
        L += ["## Anlage R (pension) - one per person"]
        L += [f"- [ ] {p.get('name', 'state pension')}: {_eur(p['amount'])} gross, start {p['start']:g}; health and care insurance "
              f"{_eur(p.get('kv_pv', 0))} goes into Anlage Vorsorgeaufwand (usually pre-filled)" for p in inp["pension"]] + [""]
    if inp["alimony"] or inp["training"]:
        L += ["## Anlage Sonderausgaben"]
        L += [f"- [ ] Unterhaltsleistungen an den geschiedenen Ehegatten ({a.get('name', 'ex-spouse')}): {_eur(a['paid'])}, their insurance "
              f"{_eur(a.get('insurance', 0))}; attach or keep the signed Anlage U" for a in inp["alimony"]]
        L += [f"- [ ] Berufsausbildungskosten ({x.get('name', 'you')}): {_eur(x['costs'])}" for x in inp["training"]] + [""]
    if inp.get("alimony_received"):
        L += ["## Anlage SO", f"- [ ] Unterhaltsleistungen received from your ex-spouse: {_eur(inp['alimony_received'])}", ""]
    if inp.get("medical_costs") or s["disability"]:
        L += ["## Anlage Aussergewoehnliche Belastungen"]
        if inp.get("medical_costs"):
            L.append(f"- [ ] Krankheitskosten and similar: {_eur(inp['medical_costs'])} after refunds (full amount; the Finanzamt "
                     "subtracts your own burden)")
        for p in inp["disability"]:
            L.append(f"- [ ] Behinderten-Pauschbetrag, {p.get('name', 'person')}: " + ("helpless or blind" if p.get("helpless")
                     else f"degree {p['degree']:g}") + f", travel flat rate: {p.get('travel', 'none')} (for a child: Anlage Kind)")
        for c in inp["care"]:
            L.append(f"- [ ] Pflege-Pauschbetrag, {c.get('name', 'person')}: care grade {c['grade']:g}, {c.get('caregivers', 1):g} carer(s)")
        L.append("")
    if s["support"]:
        L += ["## Anlage Unterhalt - one block per person"]
        for u in s["support"]:
            L.append(f"- [ ] {u['name']}: paid {_eur(u['paid'])} by bank transfer; country of residence, months, own income and "
                     "assets, other supporters (ELSTER works out the limit)")
        L.append("")
    if s["household"]:
        L += ["## Anlage Haushaltsnahe Aufwendungen (labour cost only, paid by bank transfer)"]
        if inp.get("household_services"):
            L.append(f"- [ ] Haushaltsnahe Dienstleistungen (cleaning, caretaker, garden, winter service): {_eur(inp['household_services'])}")
        if inp.get("household_minijob"):
            L.append(f"- [ ] Haushaltsnahes Beschaeftigungsverhaeltnis (minijob): {_eur(inp['household_minijob'])}")
        if inp.get("craftsman_labour"):
            L.append(f"- [ ] Handwerkerleistungen: {_eur(inp['craftsman_labour'])}")
        L.append("")

    L += ["## Before you send",
          f"- [ ] Use 'Pruefen' in ELSTER and fix every error and hint",
          f"- [ ] Compare ELSTER's calculated result with this estimate: about {_eur(s['total_range'][0])} to "
          f"{_eur(s['total_range'][1])} (positive = refund)",
          "- [ ] You submit yourself; nothing here submits anything", ""]
    if s["open_items"]:
        L += ["## Still open"] + [f"- {o}" for o in s["open_items"]]
    return "\n".join(L) + "\n"


def write(year, private_dir):
    s = summary.compute(year, private_dir)
    path = Path(private_dir) / f"{int(year)}-elster-sheet.md"
    path.write_text(build(s), encoding="utf-8")
    return path
