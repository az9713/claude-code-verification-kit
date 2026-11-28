"""Stop hook: when the code changed since the last verified state, run the checks before Claude stops.
After three failed rounds, stop and ask for a human. Exit code 2 blocks; exit code 1 does not.
Note: onFailure has no effect on Stop, so every failure path here is explicit."""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAX_ROUNDS = 3


def main():
    event = json.load(sys.stdin)
    sys.path.insert(0, str(ROOT / "tools"))
    from verify import STAMP, tree_hash

    try:
        if json.loads(STAMP.read_text())["tree"] == tree_hash():
            return 0                                    # nothing changed: a question costs nothing
    except (OSError, ValueError, KeyError):
        pass
    session = re.sub(r"[^\w-]", "_", str(event.get("session_id", "x")))   # never a path
    counter = ROOT / ".claude" / f".rounds-{session}"
    try:
        r = subprocess.run([sys.executable, str(ROOT / "tools" / "verify.py")], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=150)
        ok, output = r.returncode == 0, r.stdout[-3000:]
    except subprocess.TimeoutExpired:                   # a hung check is a failed round, with the same limit
        ok, output = False, "verify.py did not finish in 150 seconds."
    if ok:
        counter.unlink(missing_ok=True)
        return 0
    rounds = (int(counter.read_text()) if counter.exists() else 0) + 1
    if rounds > MAX_ROUNDS:
        counter.unlink(missing_ok=True)
        print(json.dumps({"systemMessage": f"Checks still fail after {MAX_ROUNDS} rounds. A human must look."}))
        return 0
    counter.write_text(str(rounds))
    print(f"Verification failed (round {rounds} of {MAX_ROUNDS}). Fix the code, not the checks.\n"
          f"{output}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:                              # fail closed and say why
        print(f"stop_check.py itself failed: {e!r}. Tell the human.", file=sys.stderr)
        sys.exit(2)
