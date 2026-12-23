"""End-to-end run: extract -> aggregate -> Claude agents (deduction-finder, return-reviewer) -> private/report.md.

Uses the Claude Agent SDK so the project's CLAUDE.md, subagents, skills, permissions and hooks all apply.
"""
import asyncio
import os
from pathlib import Path

from .aggregate import write_summary
from .extract import extract_inbox, format_report

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ROOT / "private"

AGENT_PROMPT = """Tax year {year}. Work only with files in private/.
1. Read private/my-tax-data.md (if present), private/documents.md (if present) and private/summary.json.
2. Run `python -m taxhelper intake-check` and note every unanswered or unknown question as an open item.
3. Use the deduction-finder subagent to list plausible deductions. It calls `python -m taxhelper calc ...`
   (commute, homeoffice, compare, household, unterhalt, vorsorge, zve, kap, estimate, refund, splitting).
4. If private/inputs.md exists, run `python -m taxhelper summary --year {year}` and use private/{year}-summary.md
   as the estimate (never your own arithmetic).
5. Use the return-reviewer subagent for an independent check (it runs crosscheck and deadline).
6. Write private/report.md with: summary of figures, deductions by ELSTER Anlage, calculator outputs and
   their warnings, issues ranked by risk, open items for the user. Do not invent numbers. Do not claim to file anything."""


async def _run_agent(year):
    from claude_agent_sdk import ClaudeAgentOptions, query  # lazy import
    opts = ClaudeAgentOptions(
        cwd=str(ROOT),
        setting_sources=["project"],           # loads CLAUDE.md, .claude/agents, skills, settings.json, hooks
        # "Task" and "Agent" are both listed because the subagent tool name differs between versions.
        allowed_tools=["Read", "Write(./private/**)", "Glob", "Grep", "Task", "Agent"]
                      + [f"Bash({py} -m taxhelper {c}:*)" for py in ("python", "python3")
                         for c in ("calc", "intake-check", "crosscheck", "deadline", "summary")],
        permission_mode="default",
        max_turns=60,
    )
    async for msg in query(prompt=AGENT_PROMPT.format(year=year), options=opts):
        for block in getattr(msg, "content", []) or []:
            text = getattr(block, "text", None)
            if text:
                print(text)


def _require_api_key():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise ValueError("ANTHROPIC_API_KEY is not set. Export your own key first (see README).")


def run(year, inbox=None, confirm_upload=True, skip_extract=False, skip_agent=False, force=False):
    inbox = Path(inbox) if inbox else PRIVATE / "inbox"
    extracted = PRIVATE / "extracted"
    if not skip_extract and inbox.exists() and any(inbox.iterdir()):
        _require_api_key()
        if confirm_upload:
            ans = input(f"Send documents in {inbox} to the Anthropic API for extraction? [y/N] ")
            if ans.strip().lower() != "y":
                print("Aborted. Nothing was sent.")
                return
        print(format_report(extract_inbox(inbox, extracted, force=force)))
    s = write_summary(extracted, PRIVATE, year)
    print(f"Summary written to private/extracted-summary.md ({len(s['needs_review'])} item(s) need review).")
    if not skip_agent:
        from . import intake
        try:
            r = intake.check(PRIVATE / "my-tax-data.md")
            if r["unanswered"] or r["unknown"]:
                print(f"Note: my-tax-data.md has {len(r['unanswered'])} unanswered and {len(r['unknown'])} 'unknown' "
                      "question(s). Run `python -m taxhelper intake-check`; the review will be incomplete until they are answered.")
        except ValueError as err:
            print(f"Note: {err} The agent review will lack your personal situation.")
        _require_api_key()
        asyncio.run(_run_agent(year))
        print("Done. Read private/report.md and check every open item before filing in ELSTER.")
