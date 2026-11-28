"""Check the checker: break the work on purpose and require that a check FAILS.
Works on a temporary copy, so the real files never change. Usage: python tools/sabotage.py"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# (name, file, original text, broken text, check that must go red)
MUTANTS = [
    ("filter disabled", "app/search.py", "if not needle:", "if True:", "tests/test_e2e.py"),
    ("case-sensitive", "app/search.py", "needle in text.casefold()", "needle in text", "tests/test_search.py"),
    ("ingredients ignored", "app/search.py", '[r["title"], *r["ingredients"]]', '[r["title"]]', "tests/test_search.py"),
    ("one recipe renamed", "data/recipes.json", '"Shakshuka"', '"Shakshouka"', "tests/test_search.py"),
    ("box not wired", "app/index.html", "q.addEventListener('input', show);", "", "tests/test_e2e.py"),
    ("ack before write", "app/server.py", "self.reply(201, add(title))",
     "threading.Timer(0.5, add, (title,)).start()\n        self.reply(201, {})", "tools/chaos.py"),
]


def main():
    missed = 0
    for name, rel, old, new, check in MUTANTS:
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp)
            for folder in ("app", "data", "tests", "tools"):
                shutil.copytree(ROOT / folder, copy / folder)
            target = copy / rel
            text = target.read_text(encoding="utf-8")
            if old not in text:
                sys.exit(f"mutant '{name}' no longer applies to {rel}: fix the mutant list")
            target.write_text(text.replace(old, new, 1), encoding="utf-8")
            r = subprocess.run([sys.executable, check], cwd=copy, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=120)
            caught = r.returncode != 0
            missed += not caught
            clues = [line.strip() for line in (r.stdout + r.stderr).splitlines() if "Error" in line or "BROKEN" in line]
            print(f"{'CAUGHT' if caught else 'MISSED'}  {name:20} {check:22} {clues[-1][:80] if clues else '-'}")
    print(f"{len(MUTANTS) - missed}/{len(MUTANTS)} broken versions made a check fail")
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
