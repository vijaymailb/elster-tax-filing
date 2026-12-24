"""Consistency checks between code, data, docs and templates, so a change in one place cannot silently break another."""
import contextlib
import io
import json
import re
import tempfile
import unittest
from pathlib import Path

from taxhelper import calc, cli, extract, intake
from taxhelper.aggregate import aggregate

ROOT = Path(__file__).resolve().parents[1]
FIGS = json.loads((ROOT / "data" / "key_figures.json").read_text(encoding="utf-8"))["years"]


def text(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


class WiringTests(unittest.TestCase):
    def test_all_years_have_identical_keys_and_valid_status(self):
        base = set(FIGS["2025"])
        for year, block in FIGS.items():
            self.assertEqual(set(block), base, f"year {year} differs from 2025")
            for k, v in block.items():
                self.assertIn(v["status"], ("verified", "reported", "unverified"), f"{year}.{k}")
                self.assertIsInstance(v["value"], (int, float), f"{year}.{k}")

    def test_every_figure_used_by_calc_exists(self):
        used = set(re.findall(r'f\.get\("([a-z0-9_]+)"\)', text("taxhelper/calc.py")))
        used |= {f"laendergruppe_{g}_factor" for g in (1, 2, 3, 4)}
        for year, block in FIGS.items():
            self.assertFalse(used - set(block), f"{year} lacks {used - set(block)}")

    def test_key_figures_md_matches_json(self):
        md = text("knowledge/key-figures.md")
        years = sorted(FIGS)
        self.assertIn("| Item | " + " | ".join(years) + " |", md)

        def row(label):
            line = next(l for l in md.splitlines() if l.startswith(f"| {label}"))
            return [c.strip() for c in line.strip("|").split("|")][1:1 + len(years)]

        for y, g, c in zip(years, row("Grundfreibetrag"), row("Maintenance cap")):
            self.assertEqual(g, f"{FIGS[y]['grundfreibetrag']['value']:,} EUR", f"Grundfreibetrag {y}")
            self.assertEqual(c, f"{FIGS[y]['unterhalt_hoechstbetrag']['value']:,} EUR", f"maintenance cap {y}")

    def test_tariff_is_continuous_at_zone_boundaries(self):
        for year, block in FIGS.items():
            for k in ("tarif_z2_end", "tarif_z3_end", "tarif_z4_end"):
                x = block[k]["value"]
                a, b = calc.income_tax(int(year), x)["income_tax"], calc.income_tax(int(year), x + 1)["income_tax"]
                self.assertLessEqual(abs(b - a), 1, f"{year} {k}")

    def test_docs_reference_existing_files_and_real_commands(self):
        files = ["CLAUDE.md", "README.md", "UPDATING.md"] + [f"knowledge/{p.name}" for p in (ROOT / "knowledge").glob("*.md")]
        for f in files:
            for p in set(re.findall(r"`((?:knowledge|templates|data|examples|taxhelper|tests)/[A-Za-z0-9_./-]+)`", text(f))):
                if "*" not in p:
                    self.assertTrue((ROOT / p).exists(), f"{f} mentions missing {p}")
        cli_src = text("taxhelper/cli.py")
        for cmd in set(re.findall(r"python3? -m taxhelper ([a-z][\w-]*(?: [a-z][\w-]*)?)", text("README.md") + text("CLAUDE.md"))):
            name = cmd.split()[-1] if cmd.startswith("calc ") else cmd.split()[0]
            self.assertIn(f'"{name}"', cli_src, f"documented command '{cmd}' is not in the CLI")

    def test_agent_files_reference_real_commands(self):
        """Every `python -m taxhelper X` in skills, agents, knowledge and the pipeline prompt exists in the CLI."""
        cli_src = text("taxhelper/cli.py")
        files = list((ROOT / ".claude").rglob("*.md")) + list((ROOT / "knowledge").glob("*.md")) + [ROOT / "taxhelper" / "pipeline.py"]
        for f in files:
            src = f.read_text(encoding="utf-8")
            for cmd in set(re.findall(r"python3? -m taxhelper ([a-z][\w-]*(?: [a-z][\w-]*)?)", src)):
                parts = cmd.split()
                name = parts[1] if parts[0] == "calc" and len(parts) > 1 else parts[0]
                self.assertIn(f'"{name}"', cli_src, f"{f.relative_to(ROOT)} mentions unknown command '{cmd}'")

    def test_every_cli_command_is_allowed_or_denied(self):
        """Each top-level subcommand has an explicit permission rule, so agents never hit a surprise prompt."""
        perms = json.loads(text(".claude/settings.json"))["permissions"]
        rules = perms["allow"] + perms["deny"]
        for name in re.findall(r'sub\.add_parser\("([\w-]+)"', text("taxhelper/cli.py")):
            for py in ("python", "python3"):
                self.assertIn(f"Bash({py} -m taxhelper {name}:*)", rules, f"no permission rule for '{py} -m taxhelper {name}'")

    def test_subagents_with_bash_say_what_they_may_run(self):
        for f in (ROOT / ".claude" / "agents").glob("*.md"):
            src = f.read_text(encoding="utf-8")
            tools = re.search(r"^tools:(.*)$", src, re.M).group(1)
            if "Bash" in tools:
                self.assertIn("Bash only for", src, f"{f.name} has Bash but no usage limit")

    def test_version_matches_pyproject(self):
        import taxhelper
        self.assertIn(f'version = "{taxhelper.__version__}"', text("pyproject.toml"))

    def test_readme_question_count_matches_template(self):
        n = len(intake.parse(text("templates/my-tax-data.template.md")))
        self.assertIn(f"{n} questions", text("README.md"))

    def test_readme_supported_years_match_data(self):
        self.assertIn(f"{min(FIGS)} to {max(FIGS)}", text("README.md"))

    def test_extract_doc_types_known_to_aggregate(self):
        agg = text("taxhelper/aggregate.py")
        for t in extract.DOC_TYPES:
            if t != "other":
                self.assertIn(f'"{t}"', agg, f"aggregate ignores doc type {t}")

    def test_aggregate_does_not_sum_documents_from_other_years(self):
        with tempfile.TemporaryDirectory() as d:
            recs = [{"doc_type": "unterhalt_payment", "source_file": "a", "warnings": [],
                     "fields": {"recipient_relationship": "mother", "amount_eur": 100, "date": "2024-05-01",
                                "paid_by_bank_transfer": True, "to_recipient_own_account": True}},
                    {"doc_type": "unterhalt_payment", "source_file": "b", "warnings": [],
                     "fields": {"recipient_relationship": "mother", "amount_eur": 200, "date": "2025-05-01",
                                "paid_by_bank_transfer": True, "to_recipient_own_account": True}}]
            for i, r in enumerate(recs):
                (Path(d) / f"{i}.json").write_text(json.dumps(r))
            s = aggregate(d, 2025)
            self.assertEqual(s["unterhalt"]["by_person"]["mother"]["paid"], 200.0)
            self.assertTrue(any("not in tax year 2025" in w for n in s["needs_review"] for w in n["warnings"]))
            self.assertEqual(aggregate(d)["unterhalt"]["by_person"]["mother"]["paid"], 300.0)

    def test_splitting_warns_on_inconsistent_separate_incomes(self):
        r = calc.splitting(2025, 60000, zve_self=10000, zve_spouse=10000)
        self.assertTrue(any("do not add up" in w for w in r["warnings"]))

    def test_cli_runs_every_documented_example(self):
        examples = [
            ["calc", "commute", "--year", "2026", "--km", "18", "--days", "190"],
            ["calc", "homeoffice", "--year", "2025", "--days", "60"],
            ["calc", "compare", "--year", "2025", "--commute", "1300", "--homeoffice", "360", "--other", "240"],
            ["calc", "household", "--year", "2025", "--handwerker", "420"],
            ["calc", "splitting", "--year", "2025", "--zve-joint", "60000"],
            ["calc", "unterhalt", "--year", "2025", "--country", "vietnam", "--paid", "2400", "--own-income", "0"],
            ["calc", "tax", "--year", "2024", "--zve", "50000"],
            ["intake-check", "--file", str(ROOT / "examples" / "sample-my-tax-data.md")],
        ]
        for argv in examples:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(cli.main(argv), 0, argv)


if __name__ == "__main__":
    unittest.main()
