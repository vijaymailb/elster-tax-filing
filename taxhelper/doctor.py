"""Setup check: finds the mistakes that quietly switch a guardrail off or mix up tax years. Changes nothing."""
import importlib.util
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

from . import figures, pii


def _git(root, *args):
    try:
        r = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    except FileNotFoundError:
        return None
    return r.stdout.strip() if r.returncode in (0, 1) else None


def run(root, today=None, version=None):
    root, rows, version = Path(root), [], tuple(version or sys.version_info[:2])

    def add(ok, good, bad, level="FIX"):
        rows.append(("OK", good) if ok else (level, bad))

    shown = ".".join(map(str, version))
    add(version >= (3, 10), f"Python {shown}",
        f"Python {shown}: the local commands work, only the Claude API flow (`run`) needs 3.10 or newer" if version >= (3, 9)
        else f"Python {shown} is too old: install 3.10 or newer", "CHECK" if version >= (3, 9) else "FIX")
    add(importlib.util.find_spec("pdfplumber"), "PDF reader installed",
        "pdfplumber is missing: pip install -r requirements.txt (needed for read-pdf)", "CHECK")
    tracked = _git(root, "ls-files", "-z", "private")
    if tracked is None:
        rows.append(("CHECK", "not a git repository, so the git checks were skipped"))
    else:
        add(_git(root, "config", "core.hooksPath") == ".githooks", "personal-data check before each commit is on",
            "personal-data check before each commit is OFF: git config core.hooksPath .githooks")
        bad = [f for f in tracked.split("\0") if f and f not in pii.ALLOWED_PRIVATE]
        add(not bad, "no private file is tracked by git", f"{len(bad)} private file(s) tracked by git: git rm --cached FILE")
        add(_git(root, "check-ignore", "private/my-tax-data.md"), "private/ is ignored by git",
            "private/ is not ignored: restore the private/* line in .gitignore")
    years = {}
    for name, rx in (("my-tax-data.md", r"tax year or years to file[^:]*:\s*(20\d\d)"), ("documents.md", r"tax_year\s*:\s*(20\d\d)"),
                     ("inputs.md", r"tax_year\s*:\s*(20\d\d)")):
        f = root / "private" / name
        if f.is_file():
            m = re.search(rx, f.read_text(encoding="utf-8-sig"), re.I)
            years[name] = m.group(1) if m else "no year"
    add(len(set(years.values())) <= 1, "the files in private/ are for the same year" if years else "private/ is empty (run new-year)",
        "the files in private/ are for different years: " + ", ".join(f"{k} {v}" for k, v in years.items()))
    cover = figures.coverage(today or date.today())
    add(not cover["missing"], "figures are up to date", cover["message"], "CHECK")
    return rows
