"""Filing deadline status from data/deadlines.json. Reported data: verify against official sources.

Stored dates are the statutory dates. Under § 108 Abs. 3 AO a deadline that ends on a Saturday, Sunday or
public holiday moves to the next working day; `effective` is that shifted date and `passed` uses it.
"""
import json
from datetime import date, timedelta
from pathlib import Path

from . import workdays

DATA = Path(__file__).resolve().parents[1] / "data" / "deadlines.json"


def _holidays(year, state=None):
    if state:
        return set(workdays.holidays(year, state))
    per_state = [set(workdays.holidays(year, s)) for s in workdays.STATES]
    return set.intersection(*per_state)  # nationwide holidays only


def next_working_day(d, state=None):
    """§ 108 Abs. 3 AO: move a deadline off weekends and public holidays (nationwide, or of `state`)."""
    while d.weekday() >= 5 or d in _holidays(d.year, state):
        d += timedelta(days=1)
    return d


def status(year, mandatory=None, adviser=False, today=None, state=None, path=DATA):
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    y = str(year)
    if y not in raw["years"]:
        raise KeyError(f"No deadlines for tax year {year}. Known years: {', '.join(sorted(raw['years']))}. "
                       "Add them to data/deadlines.json with a source.")
    d = raw["years"][y]
    today = today or date.today()
    out = {"year": int(year), "today": today.isoformat(), "status_of_data": d["status"], "warnings": []}

    def line(key):
        v = d.get(key)
        if not v:
            return None
        eff = next_working_day(date.fromisoformat(v), state)
        r = {"date": v, "effective": eff.isoformat(), "passed": eff < today, "days_left": (eff - today).days}
        if eff.isoformat() != v:
            out["warnings"].append(f"The {key} deadline {v} falls on a weekend or public holiday; under "
                                   f"§ 108 Abs. 3 AO it moves to {eff.isoformat()}.")
        return r

    out["regular"], out["adviser"], out["voluntary"] = line("regular"), line("adviser"), line("voluntary")
    if mandatory:
        key = "adviser" if adviser and out["adviser"] else "regular"
        out["applies"] = key
        out["applicable"] = out[key]
        if adviser and not out["adviser"]:
            out["warnings"].append("No adviser deadline on file for this year; check with your adviser.")
        if out[key] and out[key]["passed"]:
            out["warnings"].append("The deadline has passed: file as soon as possible. A late-filing penalty "
                                   "(Verspaetungszuschlag) of at least 25 EUR per month can apply; the Finanzamt may "
                                   "also have sent a reminder.")
    elif mandatory is False:
        out["applies"], out["applicable"] = "voluntary", out["voluntary"]
    out["warnings"].append("Deadline data is reported, not verified; confirm with the Finanzamt or ELSTER."
                           + ("" if state else " Only nationwide holidays were used for the weekend/holiday "
                              "shift; pass --state for your Finanzamt's Bundesland."))
    return out
