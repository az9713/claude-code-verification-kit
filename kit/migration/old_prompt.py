"""The OLD (production) request path. It is the oracle. Do not change it to make a comparison pass."""
import json
import sys

DEFAULT_MAX_TOKENS = 1024


def run(request):
    """Return one result for each checkpoint, in order. Stop at a rejection."""
    steps = []
    max_tokens = request.get("max_tokens", DEFAULT_MAX_TOKENS)
    ok = isinstance(request.get("user"), str) and max_tokens >= 1
    steps.append(["accept", ["ok" if ok else "reject"]])
    if not ok:
        return steps
    steps.append(["resolve settings", [str(max_tokens)]])
    pieces = [request.get("system", "You are a recipe helper."), request["user"]]
    for call in request.get("tool_calls", []):
        pieces.append(json.dumps(call))          # ensure_ascii=True and spaces after , and :
    steps.append(["build prompt", pieces])
    return steps


if __name__ == "__main__":
    for line in sys.stdin:
        print(json.dumps(run(json.loads(line))))
