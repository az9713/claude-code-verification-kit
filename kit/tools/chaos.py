"""Chaos run: load the app, kill the server mid-load, restart it, then check the two invariants.
Uses a temporary copy of the data. Kills only the process that this script started.
Usage: python tools/chaos.py [--writes 200] [--kills 3]"""
import argparse
import json
import shutil
import sys
import tempfile
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from appserver import ROOT, start  # noqa: E402

MAX_P95_MS = 500            # invariant 1: the list opens fast. Calibrate for your machine.


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--writes", type=int, default=200)
    ap.add_argument("--kills", type=int, default=3)
    args = ap.parse_args()

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        data = Path(tmp) / "recipes.json"
        shutil.copy(ROOT / "data" / "recipes.json", data)
        env = {"RECIPES_FILE": str(data)}
        server = {}
        server["proc"], server["url"] = start(env)
        acked, latencies, errors = [], [], [0]

        def request(i):
            title = f"chaos-{i}"
            try:
                body = json.dumps({"title": title}).encode()
                with urllib.request.urlopen(server["url"] + "/api/recipes", body, timeout=5) as r:
                    if r.status == 201:
                        acked.append(title)         # the server promised that this write is saved
                began = time.perf_counter()
                urllib.request.urlopen(server["url"] + "/api/recipes?q=pasta", timeout=5).read()
                latencies.append((time.perf_counter() - began) * 1000)
            except OSError:
                errors[0] += 1                      # expected while the server is down

        def killer():
            for n in range(1, args.kills + 1):
                deadline = time.time() + 60
                while len(acked) < n * args.writes // (args.kills + 1) and time.time() < deadline:
                    time.sleep(0.002)
                server["proc"].kill()
                server["proc"].wait()
                server["proc"], server["url"] = start(env)

        try:
            thread = threading.Thread(target=killer)
            thread.start()
            with ThreadPoolExecutor(8) as pool:
                list(pool.map(request, range(args.writes)))
            thread.join()
            time.sleep(1)                           # give any late write a chance before we look
            saved = {r["title"] for r in json.loads(data.read_text(encoding="utf-8"))}
        finally:
            server["proc"].kill()
            server["proc"].wait()

    lost = [t for t in acked if t not in saved]
    p95 = sorted(latencies)[int(len(latencies) * 0.95)] if latencies else float("inf")
    print(f"writes sent={args.writes} acknowledged={len(acked)} kills={args.kills} request_errors={errors[0]}")
    print(f"INVARIANT 1 p95_read_ms={p95:.0f} (limit {MAX_P95_MS}) -> {'HOLDS' if p95 <= MAX_P95_MS else 'BROKEN'}")
    print(f"INVARIANT 2 acknowledged_but_lost={len(lost)} -> {'HOLDS' if not lost else 'BROKEN'}")
    print(f"METRIC lost_writes={len(lost)}")
    return 0 if not lost and p95 <= MAX_P95_MS and acked else 1


if __name__ == "__main__":
    sys.exit(main())
