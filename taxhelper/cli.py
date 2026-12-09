import argparse
import json
import sys
from pathlib import Path

from . import calc
from .pipeline import PRIVATE, run
from .aggregate import write_summary
from .extract import extract_inbox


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

    e = sub.add_parser("extract", help="extract documents in private/inbox with the Claude API")
    e.add_argument("--inbox", default=str(PRIVATE / "inbox")); e.add_argument("--yes", action="store_true")
    g = sub.add_parser("aggregate", help="roll up private/extracted into private/summary.json")
    g.add_argument("--year", type=int)
    r = sub.add_parser("run", help="extract + aggregate + agent review")
    r.add_argument("--year", type=int, required=True); r.add_argument("--yes", action="store_true")
    r.add_argument("--skip-extract", action="store_true"); r.add_argument("--skip-agent", action="store_true")

    args = p.parse_args(argv)
    try:
        if args.cmd == "calc":
            if args.what == "commute":
                out = calc.commute(args.year, args.km, args.days, uses_car=not args.no_car)
            elif args.what == "homeoffice":
                out = calc.homeoffice(args.year, args.days)
            elif args.what == "compare":
                out = calc.compare_werbungskosten(args.year, args.commute, args.homeoffice, args.other)
            else:
                out = calc.household(args.year, args.handwerker, args.services)
            print(json.dumps(out, indent=2))
        elif args.cmd == "extract":
            if not args.yes and input("Send documents to the Anthropic API? [y/N] ").strip().lower() != "y":
                print("Aborted. Nothing was sent."); return 1
            print(f"Extracted {len(extract_inbox(args.inbox, PRIVATE / 'extracted'))} document(s).")
        elif args.cmd == "aggregate":
            write_summary(PRIVATE / "extracted", PRIVATE, args.year); print("Wrote private/summary.json")
        elif args.cmd == "run":
            run(args.year, confirm_upload=not args.yes, skip_extract=args.skip_extract, skip_agent=args.skip_agent)
    except (KeyError, ValueError) as err:
        print(f"Error: {err}", file=sys.stderr); return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
