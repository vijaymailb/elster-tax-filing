"""Scan files that git would publish for personal data: a valid Steuer-ID, a valid IBAN, files under private/ or
document files (PDF, spreadsheets, Word files, images). Used by the git pre-commit hook (.githooks/pre-commit) and by CI.

The Steuer-ID check follows the published structure (11 digits, no leading 0, one digit repeated 2 or 3 times in the
first 10, ISO 7064 MOD 11,10 check digit), so ordinary 11-digit numbers do not trigger it. Public example IBANs used
in documentation and tests are allowed.
"""
import re
import subprocess
from collections import Counter
from pathlib import Path

ELEVEN = re.compile(r"(?<!\d)([1-9]\d{10})(?!\d)")
SPACED_ID = re.compile(r"(?<!\d)(?<!\d )[1-9]\d ?\d{3} ?\d{3} ?\d{3}(?! ?\d)")  # as printed on official letters
IBAN_START = re.compile(r"(?<![A-Za-z0-9])([A-Za-z]{2})\d{2}")
# Fixed IBAN length per country, so text that follows an IBAN is never swallowed into the match.
IBAN_LENGTH = {
    "AD": 24, "AE": 23, "AL": 28, "AT": 20, "AZ": 28, "BA": 20, "BE": 16, "BG": 22, "BH": 22, "BR": 29, "CH": 21,
    "CR": 22, "CY": 28, "CZ": 24, "DE": 22, "DK": 18, "DO": 28, "EE": 20, "ES": 24, "FI": 18, "FO": 18, "FR": 27,
    "GB": 22, "GE": 22, "GI": 23, "GL": 18, "GR": 27, "GT": 28, "HR": 21, "HU": 28, "IE": 22, "IL": 23, "IS": 26,
    "IT": 27, "JO": 30, "KW": 30, "KZ": 20, "LB": 28, "LI": 21, "LT": 20, "LU": 20, "LV": 21, "MC": 27, "MD": 24,
    "ME": 22, "MK": 19, "MT": 31, "NL": 18, "NO": 15, "PK": 24, "PL": 28, "PT": 25, "QA": 29, "RO": 24, "RS": 22,
    "SA": 24, "SE": 24, "SI": 19, "SK": 24, "SM": 27, "TN": 24, "TR": 26, "UA": 29, "XK": 20}
PUBLIC_EXAMPLE_IBANS = {"DE89370400440532013000", "GB82WEST12345698765432"}
BLOCKED_SUFFIXES = (".pdf", ".xlsx", ".xls", ".csv", ".ods", ".doc", ".docx", ".odt", ".png", ".jpg", ".jpeg", ".heic",
                    ".webp", ".gif", ".tif", ".tiff", ".bmp", ".eml", ".msg", ".zip")
ALLOWED_PRIVATE = {"private/README.md"}


def steuer_id_valid(s):
    if not re.fullmatch(r"[1-9]\d{10}", s):
        return False
    counts = Counter(s[:10]).values()
    if sorted(c for c in counts if c > 1) not in ([2], [3]):
        return False
    product = 10
    for ch in s[:10]:
        total = (int(ch) + product) % 10 or 10
        product = (total * 2) % 11
    check = 11 - product
    return (0 if check == 10 else check) == int(s[10])


def _mod97(s):
    return int("".join(str(int(c, 36)) for c in s[4:] + s[:4])) % 97 == 1


def find_ibans(text):
    """[(start, end, normalised IBAN)] for every valid IBAN, any case, with or without spaces, wherever it stands."""
    out, last = [], -1
    for m in IBAN_START.finditer(text):
        if m.start() < last:
            continue
        need, i, chars = IBAN_LENGTH.get(m.group(1).upper()), m.start(), []
        while i < len(text) and len(chars) < (need or 34):
            c = text[i]
            if c.isascii() and c.isalnum():
                chars.append(c.upper())
            elif not (need and c in " \u00a0" and text[i - 1] not in " \u00a0"):
                break
            i += 1
        s = "".join(chars)
        if len(s) != need if need else len(s) < 15:
            continue
        if i < len(text) and text[i].isascii() and text[i].isalnum():
            continue  # part of a longer code
        if _mod97(s):
            out.append((m.start(), i, s))
            last = i
    return out


def find_steuer_ids(text):
    """[(start, end, digits)] for numbers that pass the Steuer-ID structure and check digit, spaced or not."""
    found = {}
    for rx in (ELEVEN, SPACED_ID):
        for m in rx.finditer(text):
            digits = m.group(0).replace(" ", "")
            if steuer_id_valid(digits):
                found[m.start()] = (m.start(), m.end(), digits)
    return [found[k] for k in sorted(found)]


def mask(text, spans, label):
    for start, end, *_ in sorted(spans, reverse=True):
        text = text[:start] + label + text[end:]
    return text


def scan_text(text):
    found = [f"possible Steuer-ID ending ...{d[-3:]}" for _, _, d in find_steuer_ids(text)]
    found += [f"possible IBAN starting {s[:4]}..." for _, _, s in find_ibans(text) if s not in PUBLIC_EXAMPLE_IBANS]
    return found


def scan_path(path):
    p = path.replace("\\", "/")
    out = []
    if (p.startswith("private/") or p == "private") and p not in ALLOWED_PRIVATE:
        out.append("file under private/ must never be committed")
    if p.lower().endswith(BLOCKED_SUFFIXES):
        out.append("document or image file type must not be committed")
    return out


def _git(*args, cwd=None):
    return subprocess.run(["git", *args], capture_output=True, cwd=cwd, check=True).stdout


def files(staged=False, cwd=None):
    """(path, bytes) for staged files (index content) or for all tracked files."""
    if staged:
        names = _git("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z", cwd=cwd).decode().split("\0")
        return [(n, _git("show", f":{n}", cwd=cwd)) for n in names if n]
    names = _git("ls-files", "-z", cwd=cwd).decode().split("\0")
    root = Path(cwd or ".")
    return [(n, (root / n).read_bytes()) for n in names if n and (root / n).is_file()]


def scan(staged=False, cwd=None):
    findings = []
    for name, data in files(staged, cwd):
        for f in scan_path(name):
            findings.append((name, f))
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            continue
        for f in scan_text(text):
            findings.append((name, f))
    return findings
