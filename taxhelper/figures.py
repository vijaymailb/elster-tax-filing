import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data" / "key_figures.json"


class Figures:
    """Year-tagged figures. Tracks which ones were used and whether they are verified."""

    def __init__(self, year, path=DATA):
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        years = raw["years"]
        if str(year) not in years:
            raise KeyError(
                f"No figures for tax year {year}. Known years: {', '.join(sorted(years))}. "
                "Add them to data/key_figures.json with a source (see UPDATING.md)."
            )
        self.year = int(year)
        self._d = years[str(year)]
        self.used = {}

    def get(self, name):
        item = self._d[name]
        self.used[name] = item["status"]
        return item["value"]

    def warnings(self):
        out = [f"'{k}' is {v}; verify against official sources." for k, v in self.used.items() if v != "verified"]
        return out


def coverage(today, path=DATA, deadlines_path=None):
    """Which tax years have figures and deadlines. exit_code 1 when the current or the previous calendar year is
    missing (the previous year is the one people file now; the current one is needed for in-year estimates)."""
    deadlines_path = deadlines_path or Path(path).with_name("deadlines.json")
    fig_years = {int(y) for y in json.loads(Path(path).read_text(encoding="utf-8"))["years"]}
    dl_years = {int(y) for y in json.loads(Path(deadlines_path).read_text(encoding="utf-8"))["years"]}
    missing = []
    for y in (today.year - 1, today.year):
        if y not in fig_years:
            missing.append(f"key figures for {y} (data/key_figures.json)")
        if y not in dl_years:
            missing.append(f"filing deadlines for {y} (data/deadlines.json)")
    msg = f"Figures: {min(fig_years)}-{max(fig_years)}; deadlines: {min(dl_years)}-{max(dl_years)}."
    if missing:
        msg += " Missing: " + "; ".join(missing) + ". Run the update-figures skill (see UPDATING.md) with official sources."
    else:
        msg += " Up to date for this and last year."
    return {"figure_years": sorted(fig_years), "deadline_years": sorted(dl_years), "missing": missing,
            "exit_code": 1 if missing else 0, "message": msg}
