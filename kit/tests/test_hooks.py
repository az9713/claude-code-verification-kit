"""Check the guards: each hook and the trusted check must FAIL on bad input and pass on good input.
Works on a temporary copy with its own git repository. Usage: python tests/test_hooks.py"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def sh(cwd, *cmd, stdin=None, env=None):
    return subprocess.run(list(cmd), cwd=cwd, input=stdin, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", **(env or {})})


def hook(repo, name, command="", env=None, **extra):
    event = {"session_id": "s1", "cwd": str(repo), "tool_input": {"command": command}, **extra}
    return sh(repo, sys.executable, str(repo / ".claude" / "hooks" / name), stdin=json.dumps(event), env=env)


def denied(result):
    return '"permissionDecision": "deny"' in result.stdout


def check(label, condition, detail=""):
    print(("ok    " if condition else "FAIL  ") + label)
    if not condition:
        sys.exit(f"{label}\n{detail}")


def main():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "repo"
        shutil.copytree(ROOT, repo, ignore=shutil.ignore_patterns(
            "__pycache__", ".verified.json", "gate.log", ".gate-*", ".rounds-*", "evidence.png", ".env", "results"))
        for cmd in (["init", "-q", "-b", "main"], ["add", "-A"],
                    ["-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "base"]):
            sh(repo, "git", *cmd)

        for cmd in ("rm -rf build", "rm -fr /", "Remove-Item x -Recurse -Force", "git push origin main --force",
                    "git -C . reset --hard HEAD~1", "psql -c 'DROP TABLE recipes'"):
            check(f"guard blocks: {cmd}", denied(hook(repo, "guard.py", cmd)))
        for cmd in ("rm build.log", "git push origin main", "python tools/verify.py"):
            check(f"guard allows: {cmd}", not denied(hook(repo, "guard.py", cmd)))

        fake = "AKIA" + "ABCDEFGHIJKLMNOP"                       # built here, so no key-like text is stored
        (repo / "app" / "config.txt").write_text(f"key={fake}\n")
        sh(repo, "git", "add", "-A")
        check("guard blocks a commit that adds a key", denied(hook(repo, "guard.py", "git commit -m x")))
        sh(repo, "git", "rm", "-qf", "app/config.txt")
        (repo / "app" / "new.txt").write_text(f"key={fake}\n")
        check("guard blocks add+commit of a NEW file with a key",
              denied(hook(repo, "guard.py", "git add -A && git commit -m x")))
        (repo / "app" / "new.txt").unlink()

        enforce = {"VERIFY_GATE_MODE": "enforce"}
        check("gate observe: allows an unverified commit", not denied(hook(repo, "commit_gate.py", "git commit -m x")))
        check("gate observe: logs would_block", '"would_block": true' in (repo / ".claude" / "gate.log").read_text())
        check("gate enforce: block 1", denied(hook(repo, "commit_gate.py", "git commit -m x", env=enforce)))
        check("gate enforce: 'Unverified:' passes",
              not denied(hook(repo, "commit_gate.py", "git commit -m 'x Unverified: docs'", env=enforce)))
        check("gate enforce: block 2", denied(hook(repo, "commit_gate.py", "git commit -m x", env=enforce)))
        check("gate enforce: third attempt passes", not denied(hook(repo, "commit_gate.py", "git commit -m x", env=enforce)))
        r = sh(repo, sys.executable, "tools/verify.py")
        check("verify.py passes on good code", r.returncode == 0, r.stdout)
        check("gate enforce: verified code passes",
              not denied(hook(repo, "commit_gate.py", "git commit -m x", env=enforce, session_id="s2")))

        check("stop: verified code stops at once", hook(repo, "stop_check.py").returncode == 0)
        search = repo / "app" / "search.py"
        good = search.read_text(encoding="utf-8")
        search.write_text(good.replace("if not needle:", "if True:"), encoding="utf-8")
        for n in (1, 2, 3):
            r = hook(repo, "stop_check.py")
            check(f"stop: broken code blocks, round {n}", r.returncode == 2 and f"round {n} of 3" in r.stderr, r.stderr)
        r = hook(repo, "stop_check.py")
        check("stop: after 3 rounds hands over to a human", r.returncode == 0 and "human must look" in r.stdout, r.stdout)

        # a change that weakens its own check
        test = repo / "tests" / "test_search.py"
        test.write_text("print('PASS')\n", encoding="utf-8")
        (repo / "tests" / "test_e2e.py").write_text("print('PASS')\n", encoding="utf-8")
        check("weakened tests pass on broken code (the false yes)",
              sh(repo, sys.executable, "tools/verify.py").returncode == 0)
        r = sh(repo, sys.executable, "tools/verify_trusted.py", "main")
        check("verify_trusted.py fails the same code", r.returncode != 0 and "FAIL" in r.stdout, r.stdout)

        r = hook(repo, "config_change.py", source="project_settings", file_path="x")
        check("config change is rejected", json.loads(r.stdout)["decision"] == "block")
        r = sh(repo, sys.executable, "tools/checklist.py", "-", stdin="app/index.html\n")
        check("checklist picks only matching items", r.stdout.startswith("2 of 4 items"), r.stdout)
    print("ALL GUARD CHECKS PASSED")


if __name__ == "__main__":
    main()
