"""Check the guards: each hook and the trusted check must FAIL on bad input and pass on good input.
Works on a temporary copy with its own git repository. Usage: python tests/test_hooks.py"""
import http.client
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from appserver import running  # noqa: E402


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


def post_status(url, length):
    """Send only the headers. A server that waits for the body fails the check with a timeout."""
    conn = http.client.HTTPConnection(url.split("//")[1], timeout=5)
    try:
        conn.putrequest("POST", "/api/recipes")
        conn.putheader("Content-Length", str(length))
        conn.endheaders()
        return conn.getresponse().status
    except TimeoutError:
        return "timeout"
    finally:
        conn.close()


def main():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "repo"
        shutil.copytree(ROOT, repo, ignore=shutil.ignore_patterns(
            "__pycache__", ".verified.json", "gate.log", ".gate-*", ".rounds-*", "evidence.png", ".env", "results"))
        for cmd in (["init", "-q", "-b", "main"], ["add", "-A"],
                    ["-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "base"]):
            sh(repo, "git", *cmd)

        for cmd in ("rm -rf build", "rm -fr /", "Remove-Item x -Recurse -Force", "git push origin main --force",
                    "git -C . reset --hard HEAD~1", "psql -c 'DROP TABLE recipes'",
                    "rm -r -f x", "rm -f -r x", "rm --recursive --force x", "rm -r x -f", "rm -Rv -f x",
                    "sudo rm -rf x", 'bash -c "rm -rf x"', "find . -exec rm -rf {} +", "rm -r \\\n -f x",
                    "rm -Recurse -Force x", "del x -r -fo",
                    "rm -rfx y", "rm -rfP y"):
            check(f"guard blocks: {cmd}", denied(hook(repo, "guard.py", cmd)))
        for cmd in ("rm build.log", "git push origin main", "python tools/verify.py", "rm -f x.log", "rm -r build",
                    "rm -Force x.log", "docker run --rm -it image", "rm -r a && cp -f b c"):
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
        for n, cmd in enumerate(("echo 'Unverified: x' && git commit -m y", "git commit -m y # Unverified: x",
                                 "git commit -m y && echo -m 'Unverified: x'", "git commit -m 'Unverified:'",
                                 "git commit -m y\necho -m 'Unverified: x'",
                                 "git commit -m y # note\necho -m 'Unverified: x'")):
            check(f"gate enforce: no bypass by {cmd}",
                  denied(hook(repo, "commit_gate.py", cmd, env=enforce, session_id=f"m{n}")))
        for n, cmd in enumerate(("git commit -am 'Unverified: docs only'", "git commit --message='Unverified: docs'",
                                 "git add a && git commit -m \"$(cat <<'EOF'\nTitle\n\nUnverified: docs\nEOF\n)\"",
                                 "git add a\ngit commit -m 'Unverified: docs'",
                                 "git commit \\\n  -m 'Unverified: docs'")):
            check(f"gate enforce: message passes: {cmd!r}",
                  not denied(hook(repo, "commit_gate.py", cmd, env=enforce, session_id=f"p{n}")))
        evil = "x/../../../escape"
        (repo / ".claude" / ".gate-x").mkdir()            # makes the unfiltered path resolve on every system
        hook(repo, "commit_gate.py", "git commit -m x", env=enforce, session_id=evil)
        check("gate: session_id cannot leave .claude", not list(Path(tmp).rglob("escape"))
              and len(list((repo / ".claude").glob(".gate-*escape"))) == 1)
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
        (repo / ".claude" / ".rounds-x").mkdir()
        hook(repo, "stop_check.py", session_id=evil)
        check("stop: session_id cannot leave .claude", not list(Path(tmp).rglob("escape"))
              and len(list((repo / ".claude").glob(".rounds-*escape"))) == 1)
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
    with running() as url:                                   # these requests are refused, so no data changes
        for length in (10_000_000, -1):
            got = post_status(url, length)
            check(f"server refuses Content-Length {length}", got == 413, got)
    print("ALL GUARD CHECKS PASSED")


if __name__ == "__main__":
    main()
