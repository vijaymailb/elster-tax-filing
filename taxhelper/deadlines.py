"""Filing deadline status from data/deadlines.json. Reported data: verify against official sources."""
import json
from datetime import date
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data" / "deadlines.json"


def status(year, mandatory=None, adviser=False, today=None, path=DATA):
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
        dt = date.fromisoformat(v)
        return {"date": v, "passed": dt < today, "days_left": (dt - today).days}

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
    out["warnings"].append("Deadline data is reported, not verified; confirm with the Finanzamt or ELSTER. "
                           "Weekend dates can move to the next working day.")
    return out
