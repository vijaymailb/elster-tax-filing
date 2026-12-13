import argparse
import json
import sys
from pathlib import Path

from . import calc
from .pipeline import PRIVATE, run
from .aggregate import write_summary
from .extract import extract_inbox, format_report
from .pipeline import _require_api_key


def main(argv=None):
    p = argparse.ArgumentParser(prog="taxhelper", description="German tax helper (employees). Not tax advice.")
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("calc", help="deterministic calculators")
    cs = c.add_subparsers(dest="what", required=True)
    a = cs.add_parser("commute"); a.add_argument("--year", type=int, required=True)
    a.add_argument("--km", type=float, required=True); a.add_argument("--days", type=int, required=True)
    a.add_argument("--no-car", action="store_true")
    a = cs.add_parser("homeoffice"); a.add_argument("--year", type=int, required=True); a.add_argument("--days", type=int, required=True)
    a = cs.add_parser("compare"); a.add_argument("--year", type=int, required=True)
    a.add_argument("--commute", type=float, default=0); a.add_argument("--homeoffice", type=float, default=0)
    a.add_argument("--other", type=float, default=0)
    a = cs.add_parser("household"); a.add_argument("--year", type=int, required=True)
    a.add_argument("--handwerker", type=float, default=0); a.add_argument("--services", type=float, default=0)

    a = cs.add_parser("unterhalt", help="maintenance for one needy relative (Anlage Unterhalt); run once per person")
    a.add_argument("--year", type=int, required=True)
    a.add_argument("--country", help="recipient's country of residence, any country in German or English; or use --group")
    a.add_argument("--group", type=int, choices=[1, 2, 3, 4], help="BMF Laendergruppe of the recipient's country")
    a.add_argument("--paid", type=float, required=True, help="EUR paid by bank transfer to the recipient's own account")
    a.add_argument("--own-income", type=float, default=0, help="recipient's own income/benefits in EUR")
    a.add_argument("--kv-pv", type=float, default=0, help="health/care insurance you paid for the recipient, EUR")
    a.add_argument("--other-supporters", type=float, default=0, help="EUR others (siblings) paid the same person")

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
                out = calc.commute(args.year, args.km, args.days, uses_car=not args.no_car)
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
                                  church_rate=args.church_rate, other_prepaid=args.prepaid)
            elif args.what == "unterhalt":
                out = calc.unterhalt(args.year, group=args.group, country=args.country, paid=args.paid,
                                     own_income=args.own_income, kv_pv_paid=args.kv_pv,
                                     other_supporters_paid=args.other_supporters)
            else:
                out = calc.household(args.year, args.handwerker, args.services)
            print(json.dumps(out, indent=2))
        elif args.cmd == "intake-check":
            from . import intake
            report = intake.check(args.file)
            print(intake.format_report(report))
            return 1 if report["unanswered"] else 0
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
