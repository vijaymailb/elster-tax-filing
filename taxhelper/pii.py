"""Scan files that git would publish for personal data: a valid Steuer-ID, a valid IBAN, files under private/ or
document files (PDF, spreadsheets). Used by the git pre-commit hook (.githooks/pre-commit) and by CI.

The Steuer-ID check follows the published structure (11 digits, no leading 0, one digit repeated 2 or 3 times in the
first 10, ISO 7064 MOD 11,10 check digit), so ordinary 11-digit numbers do not trigger it. Public example IBANs used
in documentation and tests are allowed.
"""
import re
import subprocess
from collections import Counter
from pathlib import Path

ELEVEN = re.compile(r"(?<!\d)([1-9]\d{10})(?!\d)")
IBAN_CANDIDATE = re.compile(r"\b[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]){11,30}\b")
PUBLIC_EXAMPLE_IBANS = {"DE89370400440532013000", "GB82WEST12345698765432"}
BLOCKED_SUFFIXES = (".pdf", ".xlsx", ".xls", ".csv", ".heic", ".ods")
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


def iban_valid(candidate):
    s = re.sub(r"\s", "", candidate).upper()
    if not 15 <= len(s) <= 34 or s in PUBLIC_EXAMPLE_IBANS:
        return False
    return int("".join(str(int(c, 36)) for c in s[4:] + s[:4])) % 97 == 1


def scan_text(text):
    found = [f"possible Steuer-ID ending ...{m.group(1)[-3:]}" for m in ELEVEN.finditer(text) if steuer_id_valid(m.group(1))]
    found += [f"possible IBAN starting {m.group(0)[:4]}..." for m in IBAN_CANDIDATE.finditer(text) if iban_valid(m.group(0))]
    return found


def scan_path(path):
    p = path.replace("\\", "/")
    out = []
    if (p.startswith("private/") or p == "private") and p not in ALLOWED_PRIVATE:
        out.append("file under private/ must never be committed")
    if p.lower().endswith(BLOCKED_SUFFIXES):
        out.append("document file type (PDF or spreadsheet) must not be committed")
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
