"""Grade review findings. A program check runs first; a model judges only what a program cannot.
The grader never sees the author labels. A broken grader call becomes ERROR, never a silent score.
Usage: python eval/grade.py --rubric eval/rubric_a.md --model haiku [--out eval/results/a-haiku.jsonl]"""
import argparse
import json
import math
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["same_defect", "specific"],
          "properties": {"same_defect": {"type": "boolean"}, "specific": {"type": "boolean"}}}


def judge(item, rubric, model):
    if item["finding"]["quote"].strip() not in [l.strip() for l in item["code"].splitlines()]:
        return "fail", "quoted line is not in the code"          # no model call needed
    prompt = (f"<code>\n{item['code']}\n</code>\n<answer_key>{item['answer_key']}</answer_key>\n"
              f"<finding>{item['finding']['claim']}</finding>")
    cmd = [shutil.which("claude"), "-p", "--model", model, "--system-prompt", rubric,
           "--tools", "", "--setting-sources", "", "--strict-mcp-config", "--no-session-persistence",
           "--output-format", "json", "--json-schema", json.dumps(SCHEMA)]
    try:
        with tempfile.TemporaryDirectory() as empty:            # no CLAUDE.md or project files to see
            r = subprocess.run(cmd, input=prompt, cwd=empty, capture_output=True, text=True,
                               encoding="utf-8", timeout=180, check=True)
        out = json.loads(r.stdout)["structured_output"]
        answers = {k: out[k] for k in SCHEMA["required"]}
        assert all(isinstance(v, bool) for v in answers.values())
    except Exception as e:                                       # fail loudly, exclude from the score
        return "ERROR", f"{type(e).__name__}: {str(e)[:200]}"
    return ("pass" if all(answers.values()) else "fail"), json.dumps(answers)


def wilson(k, n, z=1.96):
    p, d = k / n, 1 + z * z / n
    mid = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return mid - half, mid + half


def kappa(pairs):
    n = len(pairs)
    agree = sum(a == b for a, b in pairs) / n
    chance = sum((sum(a == c for a, _ in pairs) / n) * (sum(b == c for _, b in pairs) / n)
                 for c in ("pass", "fail"))
    return 1.0 if chance == 1 else (agree - chance) / (1 - chance)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rubric", default=str(HERE / "rubric_a.md"))
    ap.add_argument("--model", default="haiku")
    ap.add_argument("--out")
    args = ap.parse_args()
    items = [json.loads(l) for l in (HERE / "items.jsonl").read_text(encoding="utf-8").splitlines() if l]
    rubric = Path(args.rubric).read_text(encoding="utf-8")

    with ThreadPoolExecutor(4) as pool:
        verdicts = list(pool.map(lambda i: judge(i, rubric, args.model), items))

    rows = [{"id": i["id"], "label": i["author_label"], "grader": v, "why": why}
            for i, (v, why) in zip(items, verdicts)]
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    for r in rows:
        if r["grader"] != r["label"]:
            print(f"DISAGREE {r['id']}: label={r['label']} grader={r['grader']} {r['why']}")
    scored = [r for r in rows if r["grader"] != "ERROR"]
    print(f"model={args.model} rubric={Path(args.rubric).name} scored={len(scored)} errors={len(rows) - len(scored)}")
    if len(scored) < len(rows):      # preregistered: one ERROR makes the run invalid. Print no score.
        for r in rows:
            if r["grader"] == "ERROR":
                print(f"ERROR {r['id']}: {r['why']}")
        print("INVALID RUN: fix the grader. No pass rate and no kappa for a partial run.")
        return 1
    k = sum(r["grader"] == "pass" for r in scored)
    lo, hi = wilson(k, len(scored))
    agree = sum(r["grader"] == r["label"] for r in scored)
    print(f"pass_rate={k}/{len(scored)} (95% CI {lo:.0%} to {hi:.0%})  agreement={agree}/{len(scored)}  "
          f"kappa={kappa([(r['label'], r['grader']) for r in scored]):.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
