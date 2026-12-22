#!/usr/bin/env python3
"""PreToolUse guard: keep personal data inside private/ and out of git and the network.
Exit code 2 blocks the tool call and shows stderr to Claude."""
import json
import os
import re
import sys

STEUER_ID = re.compile(r"(?<!\d)[1-9]\d{10}(?!\d)")  # a Steuer-ID never starts with 0
IBAN_CANDIDATE = re.compile(r"\b[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]){11,30}\b", re.I)
NETWORK = re.compile(r"\b(curl|wget|scp|sftp|rsync|nc|ncat|ftp|ssh|telnet|requests|urllib|httpx|aiohttp|"
                     r"http\.client|socket|fetch|Invoke-WebRequest)\b")
# "private" as a path argument: private, ./private, private/x, "private/x" (not "myprivate/" or "private_notes")
PRIVATE_PATH = re.compile(r"""(?:^|[\s'"=])(?:\./)?private(?:/|(?=[\s'";|&)]|$))""")
GIT_STAGE = re.compile(r"\bgit\s+(?:-C\s+\S+\s+)?(add|commit|stash|mv)\b")
COMMIT_MSG = re.compile(r"""(?:-m|--message)(?:\s+|=)(?:"[^"]*"|'[^']*'|\S+)""")
REDIRECT = re.compile(r"(?:>>?|\btee(?:\s+-a)?)\s*(['\"]?)([^\s'\";|&]+)\1")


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


def writes_only_to_private(cmd, proj):
    """True when every redirect target of the command is under private/ and nothing goes to the network."""
    targets = [m.group(2) for m in REDIRECT.finditer(cmd)]
    if not targets or NETWORK.search(cmd):
        return False
    private = os.path.join(proj, "private") + os.sep
    return all(os.path.abspath(os.path.join(proj, t)).startswith(private) for t in targets)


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
        touches_private = bool(PRIVATE_PATH.search(cmd))
        if GIT_STAGE.search(cmd) and PRIVATE_PATH.search(COMMIT_MSG.sub(" ", cmd)):
            block("Blocked: never stage files from private/.")
        if touches_private and NETWORK.search(cmd):
            block("Blocked: private/ data must not be sent over the network.")
        if has_pii(cmd) and not writes_only_to_private(cmd, proj):
            block("Blocked: command contains something that looks like a Steuer-ID or IBAN. "
                  "It may only be written into a file under private/, with no network use.")
    sys.exit(0)


if __name__ == "__main__":
    main()
