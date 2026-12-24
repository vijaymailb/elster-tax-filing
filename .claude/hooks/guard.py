#!/usr/bin/env python3
"""PreToolUse guard: keep personal data inside private/ and out of git and the network.
Exit code 2 blocks the tool call and shows stderr to Claude."""
import importlib.util
import json
import os
import re
import shlex
import sys

STEUER_ID = re.compile(r"(?<!\d)[1-9]\d{10}(?!\d)")  # a Steuer-ID never starts with 0
NETWORK = re.compile(r"\b(curl|wget|scp|sftp|rsync|nc|ncat|ftp|ssh|telnet|requests|urllib|httpx|aiohttp|"
                     r"http\.client|socket|fetch|Invoke-WebRequest)\b")
# "private" as a path argument: private, ./private, private/x, "private/x" (not "myprivate/" or "private_notes")
PRIVATE_PATH = re.compile(r"""(?:^|[\s'"=])(?:\./)?private(?:/|(?=[\s'";|&)]|$))""")
GIT_STAGE = re.compile(r"\bgit(?:\s+(?:-[Cc]\s+\S+|--?[\w-]+(?:=\S+)?))*\s+(add|commit|stash|mv)\b")
HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1.*?\n.*?^\s*\2\s*$", re.S | re.M)
COPY = {"cp", "mv", "ln", "install", "ditto"}
PACK = {"tar", "zip", "7z", "gzip", "openssl", "base64"}
COMMIT_MSG = re.compile(r"""(?:-m|--message)(?:\s+|=)(?:"[^"]*"|'[^']*'|\S+)""")
REDIRECT = re.compile(r"(?:>>?|\btee(?:\s+-a)?)\s*(['\"]?)([^\s'\";|&]+)\1")


def _load_pii():
    """Detection code shared with the git hook and CI (taxhelper/pii.py), loaded by path so any cwd works."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "taxhelper", "pii.py")
    spec = importlib.util.spec_from_file_location("taxhelper_pii", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def block(msg):
    print(msg, file=sys.stderr)
    sys.exit(2)


def has_pii(text):
    if not text:
        return False
    pii = _load_pii()
    return bool(STEUER_ID.search(text) or pii.find_steuer_ids(text) or pii.find_ibans(text))


def writes_only_to_private(cmd, proj):
    """True when every redirect target of the command is under private/ and nothing goes to the network."""
    targets = [m.group(2) for m in REDIRECT.finditer(cmd)]
    if not targets or NETWORK.search(cmd):
        return False
    private = os.path.join(proj, "private") + os.sep
    return all(os.path.abspath(os.path.join(proj, t)).startswith(private) for t in targets)


def _segments(cmd):
    """Split a shell command into simple commands (token lists); quoted text stays in one token."""
    lex = shlex.shlex(cmd.replace("\n", " ; "), posix=True, punctuation_chars=";&|<>()")
    lex.whitespace_split = True
    lex.commenters = ""
    seg, out = [], []
    for tok in lex:
        if tok and set(tok) <= set(";&|()"):
            out.append(seg)
            seg = []
        else:
            seg.append(tok)
    out.append(seg)
    return [s for s in out if s]


def leaks_private(cmd, proj):
    """Reason when a command copies or redirects private/ content elsewhere, force-adds files or skips the git hook."""
    try:
        segments = _segments(HEREDOC.sub(" ", cmd))
    except ValueError:  # unbalanced quotes: cannot be parsed, fall back to the simple checks in main()
        return None
    root = os.path.join(proj, "private")
    cwd, reads_private = proj, False

    def inside(path):
        full = os.path.normpath(os.path.join(cwd, os.path.expanduser(path)))
        return full == root or full.startswith(root + os.sep)

    for seg in segments:
        while seg and re.match(r"^\w+=", seg[0]):
            seg = seg[1:]
        if not seg:
            continue
        name, args = os.path.basename(seg[0]), seg[1:]
        targets = [args[i + 1] for i, a in enumerate(args[:-1]) if set(a) == {">"}]
        plain = [a for i, a in enumerate(args) if not a.startswith("-") and not set(a) <= set("<>")
                 and not (i and set(args[i - 1]) == {">"})]
        if name == "tee":
            targets += plain
        if name == "cd":
            cwd = os.path.normpath(os.path.join(cwd, os.path.expanduser(plain[0]))) if plain else os.path.expanduser("~")
            continue
        if name == "git":
            verb = next((a for a in plain if a in ("add", "commit", "stash")), None)
            flags = [a for a in args if a.startswith("-")]
            if verb == "add" and any(f == "--force" or re.match(r"^-[a-zA-Z]*f", f) for f in flags):
                return "git add with force can stage ignored files such as private/."
            if verb == "stash" and any(f in ("-a", "--all") for f in flags):
                return "git stash --all includes ignored files such as private/."
            if verb == "commit" and any(f == "--no-verify" or re.match(r"^-[a-mo-zA-Z]*n", f) for f in flags):
                return "committing without the pre-commit hook skips the personal-data check."
            continue
        if any(inside(a) for a in plain):
            reads_private = True
        if name in COPY and any(re.match(r"^(-[a-zA-Z]*t|--target-directory)", a) for a in args) and any(inside(a) for a in plain):
            return "files from private/ must not be copied with -t; name the target last."
        if name in COPY and len(plain) > 1 and any(inside(a) for a in plain[:-1]) and not inside(plain[-1]):
            return "files from private/ must not be copied, moved or linked to another folder."
        if name in PACK and any(inside(a) for a in plain) and not all(inside(a) for a in plain):
            return "files from private/ must not be packed or encoded into another folder."
        if (reads_private or inside(".")) and any(not inside(x) and not x.startswith(("/dev/", "&")) and not x.isdigit()
                                                  for x in targets):
            return "content from private/ must not be written into a file outside private/."
    return None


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
        reason = leaks_private(cmd, proj)
        if reason:
            block("Blocked: " + reason)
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
