#!/usr/bin/env python3
"""PreToolUse guard: keep personal data inside private/ and out of git and the network.
Exit code 2 blocks the tool call and shows stderr to Claude."""
import json
import os
import re
import sys

STEUER_ID = re.compile(r"(?<!\d)[1-9]\d{10}(?!\d)")  # a Steuer-ID never starts with 0
IBAN_CANDIDATE = re.compile(r"\b[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]){11,30}\b", re.I)
NETWORK = re.compile(r"\b(curl|wget|scp|sftp|rsync|nc|ncat|ftp)\b")


def _iban_ok(candidate):
    """ISO 13616 mod-97 check: only real IBANs (any country) count, so hashes and codes do not."""
    s = re.sub(r"\s", "", candidate).upper()
    if not 15 <= len(s) <= 34:
        return False
    return int("".join(str(int(c, 36)) for c in s[4:] + s[:4])) % 97 == 1


def has_iban(text):
    return any(_iban_ok(m.group(0)) for m in IBAN_CANDIDATE.finditer(text))


def block(msg):
    print(msg, file=sys.stderr)
    sys.exit(2)


def has_pii(text):
    return bool(text) and bool(STEUER_ID.search(text) or has_iban(text))


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        sys.exit(0)  # not our business; never break the session on bad input
    tool = data.get("tool_name", "")
    inp = data.get("tool_input", {}) or {}
    proj = os.path.abspath(os.environ.get("CLAUDE_PROJECT_DIR", os.getcwd()))
    private = os.path.join(proj, "private") + os.sep

    if tool in ("Write", "Edit", "MultiEdit"):
        path = os.path.abspath(inp.get("file_path", ""))
        texts = [inp.get("content"), inp.get("new_string")]
        texts += [e.get("new_string") for e in inp.get("edits", []) or [] if isinstance(e, dict)]
        if not path.startswith(private) and any(has_pii(t) for t in texts):
            block("Blocked: content looks like a Steuer-ID or IBAN. Personal data may only be written under private/.")

    if tool == "Bash":
        cmd = inp.get("command", "")
        if re.search(r"\bgit\s+(add|commit|stash)\b", cmd) and "private/" in cmd:
            block("Blocked: never stage files from private/.")
        if "private/" in cmd and NETWORK.search(cmd):
            block("Blocked: private/ data must not be sent over the network.")
        if has_pii(cmd) and "private/" not in cmd:
            block("Blocked: command contains something that looks like a Steuer-ID or IBAN.")
    sys.exit(0)


if __name__ == "__main__":
    main()
