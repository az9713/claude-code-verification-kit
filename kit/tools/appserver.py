"""Start the app on a free port. Stop it with the process handle that we own. Never kill by name."""
import contextlib
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def start(env=None, root=ROOT):
    proc = subprocess.Popen([sys.executable, str(root / "app" / "server.py"), "0"],
                            stdout=subprocess.PIPE, text=True, env={**os.environ, **(env or {})})
    line = proc.stdout.readline().strip()
    if not line:
        proc.kill()
        raise RuntimeError("server did not start")
    return proc, f"http://127.0.0.1:{line}"


@contextlib.contextmanager
def running(env=None, root=ROOT):
    proc, url = start(env, root)
    try:
        yield url
    finally:
        proc.kill()
        proc.wait()
