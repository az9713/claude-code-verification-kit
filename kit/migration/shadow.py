"""Differential (shadow) test: old and new get the same inputs. Compare step by step, piece by piece.
A difference record holds the SHAPE of the difference (step, piece, first byte, lengths), never the text.
Usage: python migration/shadow.py migration/new_prompt_v1.mjs [--n 2000] [--seed 0]"""
import argparse
import json
import random
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORDS = ["pasta", "soup", "crème", "🍝", "日本", 'say "hi"', "a\nb", "tab\there", "", "100%"]


def requests(n, seed):
    rng = random.Random(seed)
    text = lambda: " ".join(rng.choice(WORDS) for _ in range(rng.randrange(1, 4)))
    for _ in range(n):
        req = {"user": text()}
        if rng.random() < 0.3:
            req["system"] = text()
        if rng.random() < 0.3:
            req["max_tokens"] = rng.choice([0, 1, 256, 4096])
        if rng.random() < 0.4:
            req["tool_calls"] = [{"name": "search", "input": {"q": text(), "limit": rng.randrange(5)}}]
        yield req


def batch(cmd, reqs):
    payload = "".join(json.dumps(r) + "\n" for r in reqs)
    out = subprocess.run(cmd, input=payload, capture_output=True, text=True, encoding="utf-8",
                         check=True, timeout=120).stdout.splitlines()
    if len(out) != len(reqs):                      # fail loudly: never compare a short batch
        sys.exit(f"{cmd[-1]} returned {len(out)} results for {len(reqs)} inputs")
    return [json.loads(line) for line in out]


def first_difference(old, new):
    for (step, a), (_, b) in zip(old, new):
        for i in range(max(len(a), len(b))):
            x = a[i].encode() if i < len(a) else b""
            y = b[i].encode() if i < len(b) else b""
            if x != y:
                at = next((k for k, (p, q) in enumerate(zip(x, y)) if p != q), min(len(x), len(y)))
                return step, i, at, len(y) - len(x), len(x), len(y)
    if len(old) != len(new):
        return "step count", 0, 0, len(new) - len(old), len(old), len(new)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("candidate")
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    reqs = list(requests(args.n, args.seed))
    old = batch([sys.executable, str(HERE / "old_prompt.py")], reqs)
    new = batch(["node", args.candidate], reqs)
    groups, examples = Counter(), {}
    for a, b in zip(old, new):
        diff = first_difference(a, b)
        if diff:
            step, piece, at, delta, len_old, len_new = diff
            key = (step, piece, at if step == "accept" else None, (delta > 0) - (delta < 0))
            groups[key] += 1
            examples.setdefault(key, (step, piece, at, len_old, len_new))
    matched = args.n - sum(groups.values())
    print(f"compared={args.n} matched={matched} METRIC match_rate={100 * matched / args.n:.1f}%")
    for key, count in groups.most_common():
        step, piece, at, len_old, len_new = examples[key]
        print(f"  {count:5}x  step={step!r} piece={piece} first_diff_byte={at} old={len_old}B new={len_new}B")
    return 1 if groups else 0


if __name__ == "__main__":
    sys.exit(main())
