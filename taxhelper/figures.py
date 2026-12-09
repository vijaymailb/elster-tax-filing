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
