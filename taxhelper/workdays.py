"""Commute-day helper: working days in a year minus public holidays (by Bundesland), vacation, sickness, home office.

Deterministic, no network. Public holidays are rule-based and approximate: municipal holidays (for example
Augsburg's Friedensfest, Corpus Christi in parts of Saxony and Thuringia, Assumption Day in parts of Bavaria)
and one-off holidays other than those listed are not covered. Only days you really travelled to the workplace count.
"""
from datetime import date, timedelta

STATES = {"BW": "Baden-Wuerttemberg", "BY": "Bayern", "BE": "Berlin", "BB": "Brandenburg", "HB": "Bremen",
          "HH": "Hamburg", "HE": "Hessen", "MV": "Mecklenburg-Vorpommern", "NI": "Niedersachsen",
          "NW": "Nordrhein-Westfalen", "RP": "Rheinland-Pfalz", "SL": "Saarland", "SN": "Sachsen",
          "ST": "Sachsen-Anhalt", "SH": "Schleswig-Holstein", "TH": "Thueringen"}
_ALIASES = {"baden-wuerttemberg": "BW", "baden-württemberg": "BW", "bavaria": "BY", "bayern": "BY", "berlin": "BE",
            "brandenburg": "BB", "bremen": "HB", "hamburg": "HH", "hesse": "HE", "hessen": "HE",
            "mecklenburg-vorpommern": "MV", "lower saxony": "NI", "niedersachsen": "NI",
            "north rhine-westphalia": "NW", "nordrhein-westfalen": "NW", "nrw": "NW",
            "rhineland-palatinate": "RP", "rheinland-pfalz": "RP", "saarland": "SL", "saxony": "SN",
            "sachsen": "SN", "saxony-anhalt": "ST", "sachsen-anhalt": "ST", "schleswig-holstein": "SH",
            "thuringia": "TH", "thueringen": "TH", "thüringen": "TH"}


def state_code(s):
    k = str(s).strip()
    if k.upper() in STATES:
        return k.upper()
    k = k.lower()
    if k in _ALIASES:
        return _ALIASES[k]
    raise ValueError(f"Unknown Bundesland '{s}'. Use a two-letter code ({', '.join(STATES)}) or the state name.")


def easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month, day = divmod(h + l - 7 * m + 114, 31)
    return date(y, month, day + 1)


def holidays(year, state):
    st = state_code(state)
    e = easter(year)
    h = {date(year, 1, 1): "Neujahr", e - timedelta(days=2): "Karfreitag", e + timedelta(days=1): "Ostermontag",
         date(year, 5, 1): "Tag der Arbeit", e + timedelta(days=39): "Christi Himmelfahrt",
         e + timedelta(days=50): "Pfingstmontag", date(year, 10, 3): "Tag der Deutschen Einheit",
         date(year, 12, 25): "1. Weihnachtstag", date(year, 12, 26): "2. Weihnachtstag"}
    if st in ("BW", "BY", "ST"):
        h[date(year, 1, 6)] = "Heilige Drei Koenige"
    if (st == "BE" and year >= 2019) or (st == "MV" and year >= 2023):
        h[date(year, 3, 8)] = "Internationaler Frauentag"
    if st == "BE" and year == 2025:
        h[date(2025, 5, 8)] = "80. Jahrestag Kriegsende (Berlin, einmalig)"
    if st in ("BW", "BY", "HE", "NW", "RP", "SL"):
        h[e + timedelta(days=60)] = "Fronleichnam"
    if st == "SL":
        h[date(year, 8, 15)] = "Mariae Himmelfahrt"
    if st in ("BB", "MV", "SN", "ST", "TH") or (st in ("HB", "HH", "NI", "SH") and year >= 2018):
        h[date(year, 10, 31)] = "Reformationstag"
    if st in ("BW", "BY", "NW", "RP", "SL"):
        h[date(year, 11, 1)] = "Allerheiligen"
    if st == "SN":
        d = date(year, 11, 22)
        while d.weekday() != 2:
            d -= timedelta(days=1)
        h[d] = "Buss- und Bettag"
    if st == "TH" and year >= 2019:
        h[date(year, 9, 20)] = "Weltkindertag"
    return h


def commute_days(year, state, vacation_days=0, sick_days=0, home_office_days=0, other_absent_days=0,
                 weekdays=(0, 1, 2, 3, 4), office_days=None):
    """Estimate office days. weekdays: Monday=0 ... Sunday=6 that you normally work (default Monday to Friday).

    vacation_days, sick_days, other_absent_days: counted in working days that are NOT public holidays.
    """
    for n, v in (("vacation_days", vacation_days), ("sick_days", sick_days),
                 ("home_office_days", home_office_days), ("other_absent_days", other_absent_days)):
        if v < 0:
            raise ValueError(f"{n} must be >= 0")
    if not weekdays or any(w not in range(7) for w in weekdays):
        raise ValueError("weekdays must be numbers 0 (Monday) to 6 (Sunday)")
    year = int(year)
    hol = holidays(year, state)
    d, total = date(year, 1, 1), 0
    while d.year == year:
        if d.weekday() in weekdays:
            total += 1
        d += timedelta(days=1)
    on_work = {k: v for k, v in hol.items() if k.weekday() in weekdays}
    base = total - len(on_work)
    result = base - vacation_days - sick_days - home_office_days - other_absent_days
    warnings = ["Public holidays are rule-based and approximate; local or one-off holidays may be missing. "
                "Use the number of days you actually travelled to the workplace.",
                "Do not count days of sickness, vacation, home office, public holidays or business trips "
                "(trips with a separate Reisekosten claim)."]
    if result < 0:
        warnings.append("Absences exceed working days; check vacation_days and sick_days.")
    out = {"year": year, "state": state_code(state), "scheduled_weekdays": total,
           "public_holidays_on_workdays": len(on_work),
           "holidays": {k.isoformat(): v for k, v in sorted(on_work.items())},
           "working_days_after_holidays": base, "commute_days_estimate": max(result, 0),
           "warnings": warnings}
    if office_days is not None:
        if office_days < 0:
            raise ValueError("office_days must be >= 0")
        if home_office_days:
            raise ValueError("Give either office_days or home_office_days, not both.")
        home = base - vacation_days - sick_days - other_absent_days - office_days
        out.pop("commute_days_estimate")
        out["office_days"] = office_days
        out["home_office_days_estimate"] = max(home, 0)
        if home < 0:
            warnings.append("Office days plus absences exceed working days; check the numbers.")
        warnings.append("Home-office days count only for days you worked mainly at home and did not go to the office "
                        "(unless no other workplace was available that day).")
    return out
