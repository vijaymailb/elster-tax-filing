"""End-to-end run: extract -> aggregate -> Claude agents (deduction-finder, return-reviewer) -> private/report.md.

Uses the Claude Agent SDK so the project's CLAUDE.md, subagents, skills, permissions and hooks all apply.
"""
import asyncio
from pathlib import Path

from .aggregate import write_summary
from .extract import extract_inbox

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ROOT / "private"

AGENT_PROMPT = """Tax year {year}. Work only with files in private/.
1. Read private/my-tax-data.md (if present) and private/summary.json.
2. Use the deduction-finder subagent to list plausible deductions. It may call
   `python -m taxhelper calc ...` for commute, home office, comparison and household amounts.
3. Use the return-reviewer subagent for an independent check.
4. Write private/report.md with: summary of figures, deductions by ELSTER Anlage, calculator outputs,
   issues ranked by risk, open items for the user. Do not invent numbers. Do not claim to file anything."""


async def _run_agent(year):
    from claude_agent_sdk import ClaudeAgentOptions, query  # lazy import
    opts = ClaudeAgentOptions(
        cwd=str(ROOT),
        setting_sources=["project"],           # loads CLAUDE.md, .claude/agents, skills, settings.json, hooks
        allowed_tools=["Read", "Write", "Glob", "Grep", "Task", "Bash(python -m taxhelper calc:*)"],
        permission_mode="default",
        max_turns=40,
    )
    async for msg in query(prompt=AGENT_PROMPT.format(year=year), options=opts):
        for block in getattr(msg, "content", []) or []:
            text = getattr(block, "text", None)
            if text:
                print(text)


def run(year, inbox=None, confirm_upload=True, skip_extract=False, skip_agent=False):
    inbox = Path(inbox) if inbox else PRIVATE / "inbox"
    extracted = PRIVATE / "extracted"
    if not skip_extract and inbox.exists() and any(inbox.iterdir()):
        if confirm_upload:
            ans = input(f"Send documents in {inbox} to the Anthropic API for extraction? [y/N] ")
            if ans.strip().lower() != "y":
                print("Aborted. Nothing was sent.")
                return
        recs = extract_inbox(inbox, extracted)
        print(f"Extracted {len(recs)} document(s).")
    s = write_summary(extracted, PRIVATE, year)
    print(f"Summary written to private/extracted-summary.md ({len(s['needs_review'])} item(s) need review).")
    if not skip_agent:
        asyncio.run(_run_agent(year))
