"""Print only the reliability items whose trigger matches the changed files.
Usage: python tools/checklist.py [base=main]   or pipe file names: git diff --name-only | python tools/checklist.py -"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main(base="main"):
    if base == "-":
        files = sys.stdin.read().split()
    else:
        files = subprocess.run(["git", "-C", str(ROOT), "diff", "--name-only", "--relative", base],
                               capture_output=True, text=True, check=True).stdout.split()
    items = json.loads((ROOT / "reliability-checklist.json").read_text(encoding="utf-8"))
    hits = [i for i in items if any(re.search(i["trigger"], f) for f in files)]
    print(f"{len(hits)} of {len(items)} items apply to {len(files)} changed files")
    for i in hits:
        print(f"[ ] {i['id']}: {i['check']}")


if __name__ == "__main__":
    main(*sys.argv[1:])
