#!/usr/bin/env python3
"""PreToolUse guard: keep personal data inside private/ and out of git.
Exit code 2 blocks the tool call and shows stderr to Claude."""
import json, os, re, sys

data = json.load(sys.stdin)
tool = data.get("tool_name", "")
inp = data.get("tool_input", {}) or {}
proj = os.environ.get("CLAUDE_PROJECT_DIR", os.getcwd())

STEUER_ID = re.compile(r"(?<!\d)\d{11}(?!\d)")
IBAN = re.compile(r"\bDE\d{2}(?:\s?\d{4}){4}\s?\d{2}\b", re.I)

def block(msg):
    print(msg, file=sys.stderr)
    sys.exit(2)

if tool in ("Write", "Edit"):
    path = os.path.abspath(inp.get("file_path", ""))
    private = os.path.join(os.path.abspath(proj), "private") + os.sep
    content = inp.get("content") or inp.get("new_string") or ""
    if not path.startswith(private) and (STEUER_ID.search(content) or IBAN.search(content)):
        block("Blocked: content looks like a Steuer-ID or IBAN. Personal data may only be written under private/.")

if tool == "Bash":
    cmd = inp.get("command", "")
    if re.search(r"\bgit\s+(add|commit)\b", cmd) and re.search(r"private/|\bgit\s+add\s+(-A|--all|\.)", cmd) and "private/" in cmd:
        block("Blocked: never stage files from private/.")
    if "private/" in cmd and re.search(r"\b(curl|wget|scp|nc|rsync|sftp)\b", cmd):
        block("Blocked: private/ data must not be sent over the network.")
sys.exit(0)
