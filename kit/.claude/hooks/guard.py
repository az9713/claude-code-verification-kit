"""PreToolUse (Bash|PowerShell): block destructive commands and commits that contain a secret.
This is a text match, so treat it as a safety net. The hard boundary is the sandbox."""
import json
import re
import subprocess
import sys
from pathlib import Path

DESTRUCTIVE = [
    (r"\brm\s+(-\w*\s+)*-\w*([rR]\w*f|f\w*[rR])", "recursive forced delete"),
    (r"(?i)\bremove-item\b(?=.*-recurse)(?=.*-force)", "recursive forced delete"),
    (r"\bgit\s+(\S+\s+)*push\s+(.*\s)?(--force\b|-f\b)", "force push"),
    (r"\bgit\s+(\S+\s+)*reset\s+--hard\b", "git reset --hard"),
    (r"(?i)\bdrop\s+(table|database)\b", "drop table or database"),
]
SECRETS = [r"AKIA[0-9A-Z]{16}", r"sk-ant-[A-Za-z0-9_\-]{20,}", r"gh[pousr]_[A-Za-z0-9]{36,}",
           r"-----BEGIN [A-Z ]*PRIVATE KEY-----"]


def deny(reason):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                             "permissionDecisionReason": reason}}))
    sys.exit(0)


def main():
    event = json.load(sys.stdin)
    command = event.get("tool_input", {}).get("command", "")
    for pattern, name in DESTRUCTIVE:
        if re.search(pattern, command):
            deny(f"Blocked by guard.py: {name}. Ask the human to run this command.")
    if re.search(r"\bgit\b.*\bcommit\b", command):
        # also read unstaged changes: `git add x && git commit` stages after this hook runs
        diff = "".join(subprocess.run(["git", "diff", *extra, "-U0"], cwd=event["cwd"], capture_output=True,
                                      text=True, encoding="utf-8", errors="replace").stdout
                       for extra in (["--cached"], []))
        added = "\n".join(l for l in diff.splitlines() if l.startswith("+"))
        if re.search(r"\bgit\b.*\badd\b", command):       # new files are not in `git diff` yet
            new = subprocess.run(["git", "ls-files", "--others", "--exclude-standard", "-z"], cwd=event["cwd"],
                                 capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
            for name in filter(None, new.split("\0")):
                path = Path(event["cwd"]) / name
                if path.is_file() and path.stat().st_size < 1_000_000:
                    added += "\n" + path.read_text(encoding="utf-8", errors="replace")
        if any(re.search(p, added) for p in SECRETS):
            deny("Blocked by guard.py: an added line looks like a secret. Remove it from the change.")


if __name__ == "__main__":
    main()
