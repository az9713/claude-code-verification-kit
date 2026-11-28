"""PreToolUse commit gate. Was this exact code verified by tools/verify.py?
Mode: env VERIFY_GATE_MODE = off | observe (default) | enforce.
observe: log what enforce would block. enforce: block, but
  - allow a commit whose -m / --message text contains "Unverified: <reason>"
    (a message from -F or from an editor is not read),
  - allow the third attempt in a session, so that Claude cannot get stuck."""
import json
import os
import re
import shlex
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from verify import STAMP, tree_hash  # noqa: E402


def unverified_in_message(command):
    """True only when 'Unverified: <reason>' is in a message of `git commit`. Text elsewhere does not count."""
    command = re.sub(r"[\\`]\r?\n", " ", command)           # join continued lines
    lex = shlex.shlex(command, posix=True, punctuation_chars=True)
    lex.whitespace, lex.commenters = " \t\r", ""            # a newline ends a command, so keep it as a token
    try:
        tokens = list(lex)
    except ValueError:                                      # unreadable quoting: no bypass
        return False
    seen_git = in_commit = take = comment = False
    for token in tokens:
        if token in ("&&", "||", ";", "|", "&", "\n"):
            seen_git = in_commit = take = False
            comment = comment and token != "\n"
        elif comment or token == "#":
            comment = True
        elif take:
            if re.search(r"Unverified:\s*\S", token):
                return True
            take = False
        elif in_commit:
            if token == "--message" or re.fullmatch(r"-[a-zA-Z]*m", token):
                take = True
            elif re.match(r"(?s)(--message=|-m).*Unverified:\s*\S", token):
                return True
        else:
            seen_git = seen_git or token == "git"
            in_commit = seen_git and token == "commit"
    return False


def main():
    event = json.load(sys.stdin)
    command = event.get("tool_input", {}).get("command", "")
    mode = os.environ.get("VERIFY_GATE_MODE", "observe")
    if mode == "off" or not re.search(r"\bgit\b.*\bcommit\b", command):
        return
    try:
        verified = json.loads(STAMP.read_text())["tree"] == tree_hash()
    except (OSError, ValueError, KeyError):
        verified = False
    how = "verify.py" if verified else "none"
    with open(ROOT / ".claude" / "gate.log", "a", encoding="utf-8") as log:   # query this for "none"
        log.write(json.dumps({"time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                              "mode": mode, "verified": how, "would_block": not verified}) + "\n")
    if verified or mode != "enforce" or unverified_in_message(command):
        return
    session = re.sub(r"[^\w-]", "_", str(event.get("session_id", "x")))   # never a path
    counter = ROOT / ".claude" / f".gate-{session}"
    blocks = int(counter.read_text()) if counter.exists() else 0
    if blocks >= 2:
        return
    counter.write_text(str(blocks + 1))
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": "This code state is not verified. Run `python tools/verify.py`, then commit. "
                                    "If verification is not possible, add 'Unverified: <reason>' to the -m message."}}))


if __name__ == "__main__":
    main()
