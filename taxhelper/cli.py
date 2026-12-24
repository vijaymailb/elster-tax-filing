import argparse
import json
import sys
from pathlib import Path

from . import calc
from .pipeline import PRIVATE, run
from .aggregate import write_summary
from .extract import extract_inbox, format_report
from .pipeline import _require_api_key


def _rel(path):
    try:
        return str(Path(path).resolve().relative_to(Path.cwd().resolve()))
    except ValueError:
        return str(path)


def _parse_item(spec):
    """name=SSD,gross=150,date=2026-04-01,share=1[,digital][,life=13][,vat=0.07]"""
    item = {}
    for part in (p.strip() for p in spec.split(",") if p.strip()):
        if "=" in part:
            k, v = (x.strip() for x in part.split("=", 1))
            item[k] = v if k in ("name", "date") else float(v)
        elif part == "digital":
            item["digital"] = True
        else:
            raise ValueError(f"Cannot read '{part}' in --item '{spec}'. Use key=value pairs separated by commas.")
    if "life" in item:
        item["life_years"] = item.pop("life")
    if "gross" not in item:
        raise ValueError(f"--item '{spec}' needs gross=EUR.")
    return item


def main(argv=None):
    p = argparse.ArgumentParser(prog="taxhelper", description="German tax helper (employees). Not tax advice.")
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("calc", help="deterministic calculators")
    cs = c.add_subparsers(dest="what", required=True)
    a = cs.add_parser("commute"); a.add_argument("--year", type=int, required=True)
    a.add_argument("--km", type=float, required=True); a.add_argument("--days", type=int, required=True)
    a.add_argument("--no-car", action="store_true")
    a.add_argument("--employer-benefit", type=float, help="tax-free employer commute benefit (Jobticket), EUR; "
                   "default: commute_benefit from --docs-file")
    a.add_argument("--docs-file", help="private/documents.md (reads commute_benefit and checks the tax year)")
    a = cs.add_parser("equipment", help="work equipment (Arbeitsmittel): GWG, digital assets, AfA, work share")
    a.add_argument("--year", type=int, required=True)
    a.add_argument("--item", action="append", required=True,
                   help="name=SSD,gross=150,date=2026-04-01,share=1[,digital][,life=13][,vat=0.07]; repeat per item")
    a = cs.add_parser("homeoffice"); a.add_argument("--year", type=int, required=True); a.add_argument("--days", type=int, required=True)
    a = cs.add_parser("compare"); a.add_argument("--year", type=int, required=True)
    a.add_argument("--commute", type=float, default=0); a.add_argument("--homeoffice", type=float, default=0)
    a.add_argument("--other", type=float, default=0)
    a = cs.add_parser("household"); a.add_argument("--year", type=int, required=True)
    a.add_argument("--handwerker", type=float, default=0); a.add_argument("--services", type=float, default=0)
    a.add_argument("--minijob", type=float, default=0, help="yearly cost of household help in a minijob, EUR")

    a = cs.add_parser("unterhalt", help="maintenance for one needy relative (Anlage Unterhalt); run once per person")
    a.add_argument("--year", type=int, required=True)
    a.add_argument("--country", help="recipient's country of residence, any country in German or English; or use --group")
    a.add_argument("--group", type=int, choices=[1, 2, 3, 4], help="BMF Laendergruppe of the recipient's country")
    a.add_argument("--paid", type=float, required=True, help="EUR paid by bank transfer to the recipient's own account")
    a.add_argument("--own-income", type=float, default=0, help="recipient's own income/benefits in EUR")
    a.add_argument("--kv-pv", type=float, default=0, help="health/care insurance you paid for the recipient, EUR")
    a.add_argument("--other-supporters", type=float, default=0, help="EUR others (siblings) paid the same person")
    a.add_argument("--months", type=float, default=12, help="months in which you supported the person")

    a = cs.add_parser("family", help="single-parent relief, childcare costs and school fees")
    a.add_argument("--year", type=int, required=True)
    a.add_argument("--single-parent", action="store_true", help="you live with your child and no other adult")
    a.add_argument("--children", type=int, default=0)
    a.add_argument("--months", type=float, default=12, help="months in which you were a single parent")
    a.add_argument("--childcare", type=float, action="append", default=[], help="yearly cost of one child under 14, EUR; repeat per child")
    a.add_argument("--school-fees", type=float, action="append", default=[], help="yearly private-school fee of one child, EUR; repeat per child")
    a = cs.add_parser("medical", help="medical and similar costs above your own burden (zumutbare Belastung)")
    a.add_argument("--year", type=int, required=True)
    a.add_argument("--costs", type=float, required=True, help="costs you paid yourself after refunds, EUR")
    a.add_argument("--income", type=float, required=True, help="gross wages minus Werbungskosten (minus single-parent relief), EUR")
    a.add_argument("--joint", action="store_true"); a.add_argument("--children", type=int, default=0)
    a = cs.add_parser("disability", help="disability and care allowances")
    a.add_argument("--year", type=int, required=True)
    a.add_argument("--person", action="append", default=[], help="name=Me,degree=50[,helpless][,share=0.5][,travel=general|severe]; repeat")
    a.add_argument("--care", action="append", default=[], help="name=Mother,grade=3[,caregivers=2]; repeat")
    a = cs.add_parser("second-home", help="second household for work (doppelte Haushaltsfuehrung)")
    a.add_argument("--year", type=int, required=True)
    a.add_argument("--months", type=float, required=True); a.add_argument("--rent", type=float, required=True, help="per month incl. utilities, EUR")
    for k, h in (("trips", "trips home, at most one per week"), ("km", "one way between both homes"),
                 ("meal-full-days", "full days away in the first 3 months"), ("meal-partial-days", "arrival and departure days in the first 3 months"),
                 ("other", "furniture and moving costs, EUR"), ("reimbursed", "tax-free employer payments, EUR")):
        a.add_argument(f"--{k}", type=float, default=0, help=h)
    abroad = lambda q: (q.add_argument("--abroad", action="store_true"),  # noqa: E731
                        q.add_argument("--full-rate", type=float, help="meal rate per full day abroad (BMF list)"),
                        q.add_argument("--partial-rate", type=float, help="meal rate per partial day abroad (BMF list)"))
    abroad(a)
    a = cs.add_parser("business-trip", help="work trips: travel, lodging and meal rates")
    a.add_argument("--year", type=int, required=True)
    a.add_argument("--other-vehicle", action="store_true", help="motorcycle or similar instead of your own car")
    for k, h in (("km", "all km driven with your own vehicle"), ("tickets", "train, flight, taxi, EUR"), ("lodging", "EUR"),
                 ("full-days", "24 hours away"), ("partial-days", "arrival, departure or more than 8 hours"),
                 ("breakfasts", "breakfasts the employer provided"), ("mains", "lunches and dinners the employer provided"),
                 ("other", "parking, fees, EUR"), ("reimbursed", "tax-free employer payments, EUR")):
        a.add_argument(f"--{k}", type=float, default=0, help=h)
    abroad(a)
    a = cs.add_parser("alimony", help="alimony to a divorced or separated spouse (Realsplitting)")
    a.add_argument("--year", type=int, required=True); a.add_argument("--paid", type=float, required=True)
    a.add_argument("--insurance", type=float, default=0, help="their basic health and care insurance you paid, EUR")
    a = cs.add_parser("training", help="first vocational training or first degree")
    a.add_argument("--year", type=int, required=True)
    a.add_argument("--costs", type=float, action="append", required=True, help="costs of one person, EUR; repeat for the spouse")
    a = cs.add_parser("pension", help="taxable part of a state pension (gesetzliche Rente)")
    a.add_argument("--year", type=int, required=True)
    a.add_argument("--amount", type=float, required=True, help="gross pension per year, EUR")
    a.add_argument("--start", type=int, required=True, help="year the pension started")
    a.add_argument("--allowance", type=float, help="tax-free amount from the last Steuerbescheid, EUR")

    a = cs.add_parser("tax", help="tariff income tax for a taxable income (zvE), one person")
    a.add_argument("--year", type=int, required=True); a.add_argument("--zve", type=float, required=True)
    a = cs.add_parser("splitting", help="joint assessment (Splitting) versus two separate assessments")
    a.add_argument("--year", type=int, required=True)
    a.add_argument("--zve-joint", type=float, required=True, help="taxable income of the couple together, EUR")
    a.add_argument("--zve-spouse", type=float, default=0, help="spouse's own taxable income, EUR (0 if not working)")
    a.add_argument("--zve-self", type=float, help="your own taxable income, EUR (default: joint minus spouse)")

    a = cs.add_parser("refund", help="rough refund or additional payment from a taxable income and amounts withheld")
    a.add_argument("--year", type=int, required=True)
    a.add_argument("--zve", type=float, required=True, help="taxable income (zvE); joint income with --joint")
    a.add_argument("--joint", action="store_true", help="joint assessment (Splitting)")
    a.add_argument("--lohnsteuer", type=float, default=0, help="Lohnsteuer withheld (all employers, both spouses if joint)")
    a.add_argument("--soli", type=float, default=0, help="Soli withheld")
    a.add_argument("--kirchensteuer", type=float, default=0, help="church tax withheld")
    a.add_argument("--church-rate", type=float, default=0, choices=[0, 0.08, 0.09], help="0, 0.08 (BY, BW) or 0.09")
    a.add_argument("--prepaid", type=float, default=0, help="other prepayments (Vorauszahlungen)")
    a.add_argument("--tax-reduction", type=float, default=0, help="household tax reduction from calc household, EUR")
    a.add_argument("--wage-replacement", type=float, default=0, help="Elterngeld, Kurzarbeitergeld etc. (Progressionsvorbehalt), EUR")
    a.add_argument("--surcharge-zve", type=float, help="zvE after the Kinderfreibetrag, base for Soli and church tax")
    a.add_argument("--kindergeld-addback", type=float, default=0, help="Kindergeld added back when the Kinderfreibetrag wins")

    a = cs.add_parser("zve", help="rough taxable income (zvE) from gross wages, with the Kindergeld/Kinderfreibetrag check")
    a.add_argument("--year", type=int, required=True)
    a.add_argument("--gross", type=float, required=True, help="taxable gross wages of all earners together, EUR")
    a.add_argument("--werbungskosten", type=float, default=0, help="itemised work costs, EUR")
    a.add_argument("--earners", type=int, default=1, help="number of people with wages")
    a.add_argument("--spouse-werbungskosten", type=float, default=0, help="itemised work costs of the second earner, EUR")
    a.add_argument("--wage-replacement", type=float, default=0, help="Elterngeld, Kurzarbeitergeld etc. (Progressionsvorbehalt), EUR")
    a.add_argument("--child-share", type=float, default=1, choices=[0.5, 1], help="0.5 for a parent filing alone who shares the allowance")
    a.add_argument("--single-parent-relief", type=float, default=0, help="from calc family, EUR")
    a.add_argument("--medical-costs", type=float, default=0, help="unreimbursed costs before the own burden, EUR")
    a.add_argument("--joint", action="store_true")
    a.add_argument("--sonderausgaben", type=float, default=0, help="Sonderausgaben other than Vorsorge, EUR")
    a.add_argument("--vorsorge", type=float, default=0, help="deductible Vorsorge amount you computed, EUR")
    a.add_argument("--other-deductions", type=float, default=0, help="e.g. Unterhalt or other deductible burdens, EUR")
    a.add_argument("--tax-free-wages", type=float, default=0, help="tax-free parts of the gross wage, EUR")
    a.add_argument("--children", type=int, default=0)
    a.add_argument("--kindergeld-months", type=int, default=12, help="months of Kindergeld per child (0 to 12)")

    a = cs.add_parser("commute-days", help="estimate office days from working days, holidays (Bundesland) and absences")
    a.add_argument("--year", type=int, required=True)
    a.add_argument("--state", required=True, help="Bundesland: code (BW, BY, ...) or name")
    a.add_argument("--vacation", type=int, default=0, help="vacation working days")
    a.add_argument("--sick", type=int, default=0, help="sick working days")
    a.add_argument("--homeoffice", type=int, default=0, help="home-office days (to estimate office days)")
    a.add_argument("--office", type=int, help="office days you know (to estimate home-office days and the flat rate)")
    a.add_argument("--other-absent", type=int, default=0)
    a.add_argument("--weekdays", default="0,1,2,3,4", help="working weekdays, Monday=0 (default 0,1,2,3,4)")

    a = cs.add_parser("vorsorge", help="deductible Vorsorge from the Lohnsteuerbescheinigung lines (estimate)")
    a.add_argument("--year", type=int, required=True)
    a.add_argument("--docs-file", help="private/documents.md with the certificate values (instead of the options below)")
    for k, h in (("rv-employee", "employee pension share"), ("rv-employer", "employer pension share"),
                 ("kv-total", "health 'Arbeitnehmerbeitraege' line (total if voluntarily insured)"),
                 ("kv-employer", "tax-free employer health subsidy (voluntarily insured only)"),
                 ("pv-total", "care 'Arbeitnehmerbeitraege' line (total if voluntarily insured)"),
                 ("pv-employer", "tax-free employer care subsidy (voluntarily insured only)"),
                 ("alv", "unemployment insurance"), ("other", "other premiums (liability, accident, risk life)")):
        a.add_argument(f"--{k}", type=float, default=0, help=h + ", EUR")
    a.add_argument("--subsidized-persons", type=int, default=1, help="persons with an employer subsidy (cap 1,900 each)")
    a.add_argument("--other-persons", type=int, default=0, help="persons without subsidy, e.g. a spouse (cap 2,800 each)")
    a.add_argument("--private-kv", action="store_true", help="private health insurance (no Krankengeld reduction)")

    a = cs.add_parser("kap", help="capital income taxed by a German bank: refund from declaring it in Anlage KAP")
    a.add_argument("--year", type=int, required=True)
    a.add_argument("--interest", type=float, required=True)
    a.add_argument("--withheld", type=float, help="tax, Soli and church tax withheld in total (default: estimated)")
    a.add_argument("--joint", action="store_true", help="joint assessment (default: single)")
    a.add_argument("--allowance-used", type=float, default=0, help="Sparer-Pauschbetrag used via a Freistellungsauftrag")
    a.add_argument("--church-rate", type=float, default=0, choices=[0, 0.08, 0.09])

    a = cs.add_parser("estimate", help="refund range: certain deductions versus certain plus borderline ones")
    a.add_argument("--year", type=int, required=True)
    a.add_argument("--gross", type=float, required=True)
    a.add_argument("--joint", action="store_true")
    a.add_argument("--earners", type=int, default=1)
    a.add_argument("--certain-werbungskosten", type=float, default=0)
    a.add_argument("--spouse-werbungskosten", type=float, default=0, help="itemised work costs of the second earner, EUR")
    a.add_argument("--wage-replacement", type=float, default=0, help="Elterngeld, Kurzarbeitergeld etc. (Progressionsvorbehalt), EUR")
    a.add_argument("--child-share", type=float, default=1, choices=[0.5, 1], help="0.5 for a parent filing alone who shares the allowance")
    a.add_argument("--single-parent-relief", type=float, default=0, help="from calc family, EUR")
    a.add_argument("--medical-costs", type=float, default=0, help="unreimbursed costs before the own burden, EUR")
    a.add_argument("--tax-reduction", type=float, default=0, help="household tax reduction from calc household, EUR")
    a.add_argument("--borderline-werbungskosten", type=float, default=0)
    a.add_argument("--sonderausgaben", type=float, default=0)
    a.add_argument("--vorsorge", type=float, default=0)
    a.add_argument("--other-deductions", type=float, default=0)
    a.add_argument("--tax-free-wages", type=float, default=0)
    a.add_argument("--children", type=int, default=0)
    a.add_argument("--kindergeld-months", type=int, default=12)
    a.add_argument("--lohnsteuer", type=float, default=0)
    a.add_argument("--soli", type=float, default=0)
    a.add_argument("--kirchensteuer", type=float, default=0)
    a.add_argument("--church-rate", type=float, default=0, choices=[0, 0.08, 0.09])
    a.add_argument("--prepaid", type=float, default=0)
    a.add_argument("--kap-interest", type=float, default=0)
    a.add_argument("--kap-withheld", type=float)
    a.add_argument("--kap-allowance-used", type=float, default=0)

    dl = sub.add_parser("deadline", help="filing deadline status for a tax year (reported data)")
    dl.add_argument("--year", type=int, required=True)
    dl.add_argument("--mandatory", action="store_true", help="filing is mandatory (for example both spouses with wages and Steuerklasse 3 and 5)")
    dl.add_argument("--voluntary", action="store_true")
    dl.add_argument("--adviser", action="store_true", help="filed through a Steuerberater or Lohnsteuerhilfeverein")
    dl.add_argument("--today", help="YYYY-MM-DD (default: today)")
    dl.add_argument("--state", help="Bundesland of your Finanzamt (for public holidays), e.g. BY")

    ny = sub.add_parser("new-year", help="archive private/my-tax-data.md and start a new one for a tax year")
    ny.add_argument("--year", type=int, required=True)
    ny.add_argument("--force", action="store_true", help="start again although the file is already for this year (it is archived)")
    ny.add_argument("--carry", action="store_true",
                    help="copy answers that rarely change, marked '(from YEAR, confirm)', for the user to confirm")
    isn = sub.add_parser("intake-sync", help="add template questions that are missing from private/my-tax-data.md")
    isn.add_argument("--file", default=str(PRIVATE / "my-tax-data.md"))
    ist = sub.add_parser("intake-set", help="record one answer in private/my-tax-data.md")
    ist.add_argument("--match", help="text of the question (unique part)")
    ist.add_argument("--all", action="store_true",
                     help="answer every unanswered question of --section with --value (not for section A)")
    ist.add_argument("--value", required=True)
    ist.add_argument("--section", help="section letter or title start, to disambiguate")
    ist.add_argument("--file", default=str(PRIVATE / "my-tax-data.md"))

    cc = sub.add_parser("crosscheck", help="find conflicts inside private/my-tax-data.md and against document values")
    cc.add_argument("--file", default=str(PRIVATE / "my-tax-data.md"))
    cc.add_argument("--docs-file", default=str(PRIVATE / "documents.md"), help="values from documents (used if it exists)")
    cc.add_argument("--inputs-file", help="facts for the estimate (default: inputs.md next to --file, used if it exists)")
    for k in ("steuerklasse", "gross", "lohnsteuer", "soli", "kirchensteuer"):
        cc.add_argument(f"--doc-{k}", type=float, help=f"{k} as shown on the document")

    sm = sub.add_parser("summary", help="run every calculator from private/inputs.md, documents.md and my-tax-data.md; "
                                         "writes private/YEAR-summary.md")
    sm.add_argument("--year", type=int, required=True)
    sm.add_argument("--private-dir", default=str(PRIVATE))
    sm.add_argument("--json", action="store_true", help="print the full result as JSON")
    es = sub.add_parser("elster-sheet", help="write private/YEAR-elster-sheet.md: what to enter in which ELSTER form")
    es.add_argument("--year", type=int, required=True)
    es.add_argument("--private-dir", default=str(PRIVATE))

    rp = sub.add_parser("read-pdf", help="read text PDFs (certificate, invoices) locally; nothing is uploaded")
    rp.add_argument("--year", type=int, required=True)
    rp.add_argument("--dir", action="append", help="folder with PDFs (default: private/ and private/inbox/)")
    rp.add_argument("--write-documents", action="store_true",
                    help="fill EMPTY lines of private/documents.md from the certificate (never overwrites)")

    ps = sub.add_parser("pii-scan", help="check files git would publish for personal data (used by the pre-commit hook and CI)")
    ps.add_argument("--message", help="scan one text file, for example the commit message")
    ps.add_argument("--staged", action="store_true", help="scan staged files only (pre-commit)")
    sub.add_parser("doctor", help="check the setup: Python, PDF reader, git hooks, private/ ignored, matching tax years")
    fc = sub.add_parser("figures-check", help="warn when key figures for the current or last tax year are missing")
    fc.add_argument("--today", help="YYYY-MM-DD (default: today)")

    ic = sub.add_parser("intake-check", help="list unanswered questions in private/my-tax-data.md")
    ic.add_argument("--file", default=str(PRIVATE / "my-tax-data.md"))

    e = sub.add_parser("extract", help="extract documents in private/inbox with the Claude API")
    e.add_argument("--inbox", default=str(PRIVATE / "inbox")); e.add_argument("--yes", action="store_true")
    e.add_argument("--force", action="store_true", help="re-extract files that were already processed")
    g = sub.add_parser("aggregate", help="roll up private/extracted into private/summary.json")
    g.add_argument("--year", type=int)
    r = sub.add_parser("run", help="extract + aggregate + agent review")
    r.add_argument("--year", type=int, required=True); r.add_argument("--yes", action="store_true")
    r.add_argument("--skip-extract", action="store_true"); r.add_argument("--skip-agent", action="store_true")
    r.add_argument("--force", action="store_true", help="re-extract files that were already processed")

    args = p.parse_args(argv)
    try:
        if args.cmd == "calc":
            if args.what == "commute":
                benefit, extra = args.employer_benefit, []
                if args.docs_file:
                    from . import docs as docmod
                    dv = docmod.load(args.docs_file, year=args.year)
                    extra = docmod.year_warnings(dv, args.year)
                    if benefit is None:
                        benefit = dv.get("commute_benefit", 0.0)
                out = calc.commute(args.year, args.km, args.days, uses_car=not args.no_car, employer_benefit=benefit or 0.0)
                out["warnings"] += extra
            elif args.what == "equipment":
                out = calc.equipment(args.year, [_parse_item(s) for s in args.item])
            elif args.what == "homeoffice":
                out = calc.homeoffice(args.year, args.days)
            elif args.what == "compare":
                out = calc.compare_werbungskosten(args.year, args.commute, args.homeoffice, args.other)
            elif args.what == "tax":
                out = calc.income_tax(args.year, args.zve)
            elif args.what == "splitting":
                out = calc.splitting(args.year, args.zve_joint, zve_spouse=args.zve_spouse, zve_self=args.zve_self)
            elif args.what == "refund":
                out = calc.refund(args.year, args.zve, joint=args.joint, withheld_lohnsteuer=args.lohnsteuer,
                                  withheld_soli=args.soli, withheld_kirchensteuer=args.kirchensteuer,
                                  church_rate=args.church_rate, other_prepaid=args.prepaid,
                                  kindergeld_addback=args.kindergeld_addback, tax_reduction=args.tax_reduction,
                                  surcharge_zve=args.surcharge_zve, wage_replacement=args.wage_replacement)
            elif args.what == "zve":
                out = calc.zve(args.year, args.gross, werbungskosten=args.werbungskosten, wage_earners=args.earners,
                               joint=args.joint, sonderausgaben=args.sonderausgaben, vorsorge_deductible=args.vorsorge,
                               other_deductions=args.other_deductions, children=args.children,
                               kindergeld_months=args.kindergeld_months, tax_free_wages=args.tax_free_wages,
                               spouse_werbungskosten=args.spouse_werbungskosten,
                               wage_replacement=args.wage_replacement, child_share=args.child_share,
                                    single_parent_relief=args.single_parent_relief, medical_costs=args.medical_costs)
            elif args.what == "commute-days":
                from . import workdays
                out = workdays.commute_days(args.year, args.state, vacation_days=args.vacation, sick_days=args.sick,
                                            home_office_days=args.homeoffice, other_absent_days=args.other_absent,
                                            weekdays=tuple(int(x) for x in args.weekdays.split(",")),
                                            office_days=args.office)
                if args.office is not None:
                    h = calc.homeoffice(args.year, out["home_office_days_estimate"])
                    out["homeoffice_flat_rate"] = h["amount"]
                    out["homeoffice_days_counted"] = h["days_counted"]
                    out["warnings"] += h["warnings"]
            elif args.what == "vorsorge":
                v = dict(rv_employee=args.rv_employee, rv_employer=args.rv_employer, kv_total=args.kv_total,
                         kv_employer=args.kv_employer, pv_total=args.pv_total, pv_employer=args.pv_employer, alv=args.alv)
                extra = []
                if args.docs_file:
                    from . import docs as docmod
                    dv = docmod.load(args.docs_file, year=args.year)
                    extra = docmod.year_warnings(dv, args.year)
                    for k in v:
                        if k in dv:
                            v[k] = dv[k]
                out = calc.vorsorge(args.year, other_sonstige=args.other, employer_subsidy_persons=args.subsidized_persons,
                                    other_persons=args.other_persons, statutory_kv=not args.private_kv, **v)
                out["warnings"] = extra + out["warnings"]
            elif args.what == "kap":
                out = calc.kap(args.year, args.interest, withheld_tax=args.withheld, joint=args.joint,
                               allowance_used=args.allowance_used, church_rate=args.church_rate)
            elif args.what == "estimate":
                out = calc.estimate(args.year, args.gross, joint=args.joint, wage_earners=args.earners,
                                    certain_werbungskosten=args.certain_werbungskosten,
                                    borderline_werbungskosten=args.borderline_werbungskosten,
                                    sonderausgaben=args.sonderausgaben, vorsorge_deductible=args.vorsorge,
                                    other_deductions=args.other_deductions, children=args.children,
                                    kindergeld_months=args.kindergeld_months, tax_free_wages=args.tax_free_wages,
                                    withheld_lohnsteuer=args.lohnsteuer, withheld_soli=args.soli,
                                    withheld_kirchensteuer=args.kirchensteuer, church_rate=args.church_rate,
                                    other_prepaid=args.prepaid, kap_interest=args.kap_interest,
                                    kap_withheld=args.kap_withheld, kap_allowance_used=args.kap_allowance_used,
                                    spouse_werbungskosten=args.spouse_werbungskosten, tax_reduction=args.tax_reduction,
                                    wage_replacement=args.wage_replacement, child_share=args.child_share,
                                    single_parent_relief=args.single_parent_relief, medical_costs=args.medical_costs)
            elif args.what == "family":
                out = calc.family(args.year, single_parent=args.single_parent, children=args.children, months=args.months,
                                  childcare=args.childcare, school_fees=args.school_fees)
            elif args.what == "medical":
                out = calc.medical(args.year, args.costs, args.income, joint=args.joint, children=args.children)
            elif args.what == "disability":
                from . import summary
                out = calc.disability(args.year, [summary._record("disability", x) for x in args.person],
                                      [summary._record("care", x) for x in args.care])
            elif args.what == "second-home":
                out = calc.second_home(args.year, args.months, args.rent, trips=args.trips, km=args.km,
                                       meal_full_days=args.meal_full_days, meal_partial_days=args.meal_partial_days,
                                       other=args.other, reimbursed=args.reimbursed, abroad=args.abroad,
                                       full_rate=args.full_rate, partial_rate=args.partial_rate)
            elif args.what == "business-trip":
                out = calc.business_trip(args.year, km=args.km, own_car=not args.other_vehicle, tickets=args.tickets, lodging=args.lodging,
                                         full_days=args.full_days, partial_days=args.partial_days, breakfasts=args.breakfasts,
                                         mains=args.mains, other=args.other, reimbursed=args.reimbursed, abroad=args.abroad,
                                         full_rate=args.full_rate, partial_rate=args.partial_rate)
            elif args.what == "alimony":
                out = calc.alimony(args.year, args.paid, args.insurance)
            elif args.what == "training":
                out = calc.training(args.year, args.costs)
            elif args.what == "pension":
                out = calc.other_income(args.year, [{"amount": args.amount, "start": args.start, "allowance": args.allowance}])
            elif args.what == "unterhalt":
                out = calc.unterhalt(args.year, group=args.group, country=args.country, paid=args.paid,
                                     own_income=args.own_income, kv_pv_paid=args.kv_pv,
                                     other_supporters_paid=args.other_supporters, months=args.months)
            else:
                out = calc.household(args.year, args.handwerker, args.services, args.minijob)
            print(json.dumps(out, indent=2))
        elif args.cmd == "deadline":
            from . import deadlines
            from datetime import date
            today = date.fromisoformat(args.today) if args.today else None
            mandatory = True if args.mandatory else (False if args.voluntary else None)
            print(json.dumps(deadlines.status(args.year, mandatory=mandatory, adviser=args.adviser, today=today,
                                              state=args.state), indent=2))
        elif args.cmd == "new-year":
            from . import intake
            archived = intake.new_year(args.year, PRIVATE, carry=args.carry, force=args.force)
            from . import figures
            known = figures.coverage(__import__("datetime").date(args.year, 6, 1))["figure_years"]
            if args.year not in known:
                print(f"Warning: no key figures for {args.year} yet (known: {', '.join(map(str, known))}). "
                      "Run the update-figures skill before estimating.")
            print(f"Started private/my-tax-data.md for {args.year}." + (f" Previous file archived as {Path(archived).name}." if archived else ""))
        elif args.cmd == "intake-sync":
            from . import intake
            added = intake.sync(args.file)
            print(f"Added {len(added)} missing question(s)." + "".join(f"\n  - {a}" for a in added))
        elif args.cmd == "intake-set":
            from . import intake
            if args.all:
                if not args.section or args.match:
                    raise ValueError("--all needs --section and no --match.")
                labels = intake.set_section(args.file, args.section, args.value)
                print(f"Recorded '{args.value}' for {len(labels)} question(s) in section {args.section}:"
                      + "".join(f"\n  - {l}" for l in labels))
            else:
                if not args.match:
                    raise ValueError("--match is required (or use --section X --all).")
                label = intake.set_answer(args.file, args.match, args.value, section=args.section)
                print(f"Recorded: {label}: {args.value}")
        elif args.cmd == "crosscheck":
            from . import consistency, docs as docmod
            path = Path(args.file)
            if not path.is_file():
                raise ValueError(f"{path} not found.")
            filedocs = docmod.load(args.docs_file) if Path(args.docs_file).is_file() else {}
            docs = {k: getattr(args, f"doc_{k}") for k in ("steuerklasse", "gross", "lohnsteuer", "soli", "kirchensteuer")
                    if getattr(args, f"doc_{k}") is not None}
            filedocs.update(docs)
            findings = consistency.check(path.read_text(encoding="utf-8-sig"), filedocs)
            inputs_file = Path(args.inputs_file) if args.inputs_file else path.with_name("inputs.md")
            if inputs_file.is_file():
                from . import summary
                findings += consistency.check_inputs(path.read_text(encoding="utf-8-sig"),
                                                     summary.parse_inputs(inputs_file.read_text(encoding="utf-8-sig")))
            print(consistency.format_report(findings))
            return 1 if any(l == "CONFLICT" for l, _ in findings) else 0
        elif args.cmd == "summary":
            from . import summary
            s, path = summary.write(args.year, args.private_dir)
            if args.json:
                print(json.dumps(s, indent=2, default=str))
            else:
                print(f"Wrote {_rel(path)}. Total estimate: {s['total_range'][0]:,.2f} to {s['total_range'][1]:,.2f} EUR "
                      f"(positive = refund). Open items: {len(s['open_items'])}.")
        elif args.cmd == "elster-sheet":
            from . import elster_sheet
            path = elster_sheet.write(args.year, args.private_dir)
            print(f"Wrote {_rel(path)}. Tick each line off in ELSTER; trust ELSTER's own labels if they differ.")
        elif args.cmd == "read-pdf":
            from . import local_extract
            dirs = [Path(d) for d in (args.dir or [PRIVATE, PRIVATE / "inbox"])]
            pdfs = sorted({p for d in dirs if d.is_dir() for p in d.glob("*.pdf")})
            r = local_extract.scan(pdfs)
            out_path = PRIVATE / "local-extracted.md"
            out_path.write_text(local_extract.to_markdown(r, args.year), encoding="utf-8")
            print(f"Read {len(pdfs)} PDF(s) locally: {len(r['certificates'])} certificate(s), {len(r['invoices'])} "
                  f"invoice(s), {len(r['skipped'])} skipped. Wrote {_rel(out_path)}.")
            if args.write_documents:
                certs = [c for c in r["certificates"] if c.get("tax_year") in (None, args.year)]
                if len(certs) != 1:
                    raise ValueError(f"Found {len(certs)} certificate(s) for {args.year}; --write-documents needs "
                                     "exactly one (fill documents.md by hand for several employers).")
                filled, conflicts = local_extract.fill_documents(PRIVATE / "documents.md", certs[0], args.year)
                print("Filled in documents.md: " + (", ".join(filled) or "nothing (all lines already set)"))
                for c in conflicts:
                    print(f"CONFLICT (not changed): {c}")
                if conflicts:
                    return 1
        elif args.cmd == "pii-scan":
            from . import pii
            findings = ([("commit message", f) for f in pii.scan_text(Path(args.message).read_text(encoding="utf-8", errors="replace"))]
                        if args.message else pii.scan(staged=args.staged))
            for name, f in findings:
                print(f"BLOCKED {name}: {f}")
            if findings:
                print("Personal data must not be committed. Unstage the file (git restore --staged FILE) or remove "
                      "the value. Example IBANs DE89370400440532013000 and GB82WEST12345698765432 are allowed.")
                return 1
            print("pii-scan: no personal data found in " + ("the commit message." if args.message else ("staged" if args.staged else "tracked") + " files."))
        elif args.cmd == "doctor":
            from . import doctor
            rows = doctor.run(PRIVATE.parent)
            print("\n".join(f"{level}: {msg}" for level, msg in rows))
            return 1 if any(level == "FIX" for level, _ in rows) else 0
        elif args.cmd == "figures-check":
            from . import figures
            from datetime import date
            today = date.fromisoformat(args.today) if args.today else date.today()
            r = figures.coverage(today)
            print(r["message"])
            return r["exit_code"]
        elif args.cmd == "intake-check":
            from . import intake
            report = intake.check(args.file)
            print(intake.format_report(report))
            return 1 if report["unanswered"] or report["to_confirm"] else 0
        elif args.cmd == "extract":
            _require_api_key()
            if not args.yes and input("Send documents to the Anthropic API? [y/N] ").strip().lower() != "y":
                print("Aborted. Nothing was sent."); return 1
            print(format_report(extract_inbox(args.inbox, PRIVATE / "extracted", force=args.force)))
        elif args.cmd == "aggregate":
            write_summary(PRIVATE / "extracted", PRIVATE, args.year); print("Wrote private/summary.json")
        elif args.cmd == "run":
            run(args.year, confirm_upload=not args.yes, skip_extract=args.skip_extract,
                skip_agent=args.skip_agent, force=args.force)
    except (KeyError, ValueError) as err:
        print(f"Error: {err}", file=sys.stderr); return 2
    except ImportError as err:
        print(f"Error: {err}. Run: pip install -r requirements.txt", file=sys.stderr); return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
