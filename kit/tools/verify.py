"""The one command that proves a change. Runs every check and stamps the verified code state.
Prints one number to improve: checks_passed. Usage: python tools/verify.py [--fast]"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STAMP = ROOT / ".claude" / ".verified.json"
CHECKS = [("properties + answer key", ["tests/test_search.py"]),
          ("end to end", ["tests/test_e2e.py", ".claude/evidence.png"])]


def tree_hash():
    """Fingerprint of the code that the checks judged. CRLF and LF give the same value."""
    h = hashlib.sha256()
    for folder in ("app", "data", "tests", "tools"):
        for f in sorted((ROOT / folder).rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts:
                h.update(f.relative_to(ROOT).as_posix().encode())
                h.update(f.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def main():
    fast = "--fast" in sys.argv
    checks = CHECKS[:1] if fast else CHECKS
    passed = 0
    for name, cmd in checks:
        r = subprocess.run([sys.executable, *cmd], cwd=ROOT, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=120)
        ok = r.returncode == 0
        passed += ok
        print(f"{'PASS' if ok else 'FAIL'} {name}")
        if not ok:
            print((r.stdout + r.stderr)[-1500:])
    print(f"METRIC checks_passed={passed}/{len(checks)}")
    if passed == len(checks) and not fast:          # only the full run earns a stamp
        STAMP.parent.mkdir(exist_ok=True)
        STAMP.write_text(json.dumps({"tree": tree_hash(), "how": "tools/verify.py"}))
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
