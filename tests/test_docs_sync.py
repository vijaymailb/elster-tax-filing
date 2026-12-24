"""Docs stay in sync with the code: every documented command and file exists, every command is documented, and the
templates list exactly the keys the tools read."""
import re
import unittest
from pathlib import Path

from taxhelper import docs, summary

ROOT = Path(__file__).resolve().parents[1]
CLI = (ROOT / "taxhelper" / "cli.py").read_text(encoding="utf-8")
TOP = set(re.findall(r'sub\.add_parser\("([\w-]+)"', CLI))
CALC = set(re.findall(r'cs\.add_parser\("([\w-]+)"', CLI))


def md_files():
    skip = {"private"}
    return [p for p in ROOT.rglob("*.md") if not (set(p.relative_to(ROOT).parts) & skip | {".git"} & set(p.parts))
            and "node_modules" not in p.parts]


class DocsSyncTests(unittest.TestCase):
    def test_documented_commands_exist_everywhere(self):
        for f in md_files() + [ROOT / "taxhelper" / "pipeline.py", ROOT / ".githooks" / "pre-commit"]:
            for cmd in re.findall(r"python3? -m taxhelper ([a-z][\w-]*(?: [a-z][\w-]*)?)", f.read_text(encoding="utf-8")):
                parts = cmd.split()
                if parts[0] == "calc" and len(parts) > 1:
                    self.assertIn(parts[1], CALC, f"{f.relative_to(ROOT)}: unknown calc '{parts[1]}'")
                else:
                    self.assertIn(parts[0], TOP | {"calc"}, f"{f.relative_to(ROOT)}: unknown command '{parts[0]}'")

    def test_every_command_is_in_readme_and_calc_skill(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        skill = (ROOT / ".claude" / "skills" / "calculate" / "SKILL.md").read_text(encoding="utf-8")
        for name in TOP - {"calc"}:
            self.assertTrue(re.search(rf"`[^`]*\b{re.escape(name)}\b", readme), f"README does not mention '{name}'")
        for name in CALC:
            self.assertIn(f"`{name}`" if f"`{name}`" in skill else name, skill, f"calculate skill lacks '{name}'")
            self.assertTrue(re.search(rf"calc {re.escape(name)}\b", readme), f"README does not mention 'calc {name}'")

    def test_readme_examples_run(self):
        """Every README example that needs no private file runs without error."""
        import contextlib
        import io
        import shlex
        from taxhelper import cli
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        ran = 0
        for line in readme.splitlines():
            m = re.match(r"python3? -m taxhelper ((?:calc|deadline|figures-check)\b.*?)(?:\s+#.*)?$", line.strip())
            if not m or "private/" in m.group(1) or "COUNTRY" in m.group(1):
                continue
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                rc = cli.main(shlex.split(m.group(1)))
            self.assertIn(rc, (0, 1), f"README example failed: {m.group(1)}")
            ran += 1
        self.assertGreater(ran, 8)

    def test_referenced_repo_paths_exist(self):
        prefixes = ("knowledge/", "templates/", "data/", "examples/", "taxhelper/", "tests/", ".claude/",
                    ".githooks/", ".github/")
        for f in md_files():
            for p in set(re.findall(r"`((?:" + "|".join(map(re.escape, prefixes)) + r")[A-Za-z0-9_./-]+)`",
                                    f.read_text(encoding="utf-8"))):
                if "*" not in p and "YEAR" not in p and not p.endswith("/"):
                    self.assertTrue((ROOT / p).exists(), f"{f.relative_to(ROOT)} mentions missing {p}")

    def test_inputs_template_matches_parser(self):
        keys = re.findall(r"^- ([a-z_]+):", (ROOT / "templates" / "inputs.template.md").read_text(encoding="utf-8"), re.M)
        self.assertEqual(set(keys), set(summary.NUMERIC) | set(summary.FLAGS) | set(summary.TEXT) | {"item"} | set(summary.RECORDS))

    def test_documents_template_matches_parser(self):
        keys = re.findall(r"^- ([a-z_]+):", (ROOT / "templates" / "documents.template.md").read_text(encoding="utf-8"), re.M)
        self.assertEqual(set(keys), set(docs.KEYS) | set(docs.TEXT_KEYS))

    def test_changelog_has_current_version(self):
        import taxhelper
        self.assertIn(f"## {taxhelper.__version__}\n", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))

    def test_user_guide_example_is_valid_input(self):
        guide = (ROOT / "docs" / "USER_GUIDE.md").read_text(encoding="utf-8")
        block = next(b for b in guide.split("```") if "- joint:" in b)
        r = summary.parse_inputs(block)
        self.assertEqual((r["joint"], len(r["items"]), len(r["support"])), (True, 1, 1))
        table = set(re.findall(r"`((?:spouse_|kap_|household_|craftsman_)[a-z_]+)`", guide))
        self.assertLessEqual(table, set(summary.NUMERIC))

    def test_guides_only_name_existing_input_lines(self):
        known = set(summary.NUMERIC) | set(summary.FLAGS) | set(summary.TEXT) | set(summary.RECORDS) | {"item", "spouse_"}
        for name in ("USER_GUIDE.md", "BENUTZERHANDBUCH.md"):
            text = (ROOT / "docs" / name).read_text(encoding="utf-8")
            for row in re.findall(r"^\| [^|]+ \| (`[a-z_`, ]+.*)\|$", text.split("## 6.")[0], re.M):
                for key in re.findall(r"`([a-z_]+)`", row):
                    self.assertIn(key, known, f"{name}: {key}")

    def test_settings_cover_agent_commands(self):
        import json
        allow = json.loads((ROOT / ".claude" / "settings.json").read_text())["permissions"]["allow"]
        for f in (ROOT / ".claude" / "agents").glob("*.md"):
            line = next((l for l in f.read_text(encoding="utf-8").splitlines() if "Bash only for" in l), "")
            line = line.split("Bash only for", 1)[-1].split("Never", 1)[0]
            for cmd in re.findall(r"`(?:python -m taxhelper )?([a-z][\w-]*)", line):
                if cmd in TOP:
                    self.assertIn(f"Bash(python -m taxhelper {cmd}:*)", allow, f"{f.name}: {cmd} not allowed")


if __name__ == "__main__":
    unittest.main()
