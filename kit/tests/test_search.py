"""Property tests (random inputs, fixed seed) and the answer-key test. Usage: python tests/test_search.py [seed]"""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
from search import search  # noqa: E402

RECIPES = json.loads((ROOT / "data" / "recipes.json").read_text(encoding="utf-8"))
GOLDEN = json.loads((ROOT / "tests" / "golden" / "recipes.json").read_text(encoding="utf-8"))
ALPHABET = "abcdefghijklmnopqrstuvwxyz ABCDEFGHIJKLMNOPQRSTUVWXYZßİé🍝-'%&"


def queries(seed, n=3000):
    rng = random.Random(seed)
    words = [w for r in RECIPES for t in [r["title"], *r["ingredients"]] for w in t.split()]
    for _ in range(n):
        if rng.random() < 0.5:              # a slice of real text, so that many queries match
            w = rng.choice(words)
            a = rng.randrange(len(w))
            yield rng.choice([str, str.upper, str.title])(w[a:rng.randrange(a, len(w)) + 1])
        else:                               # noise
            yield "".join(rng.choice(ALPHABET) for _ in range(rng.randrange(8)))


def test_properties():
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    for q in queries(seed):
        out = search(RECIPES, q)
        assert [r for r in RECIPES if r in out] == out, f"subset in original order: {q!r}"
        assert search(out, q) == out, f"idempotent: {q!r}"
        assert search(RECIPES, q.upper()) == search(RECIPES, q.lower()), f"case-insensitive: {q!r}"
        needle = q.strip().casefold()
        for r in RECIPES:                   # equivalence with a naive, obviously correct version
            expected = not needle or any(needle in t.casefold() for t in [r["title"], *r["ingredients"]])
            assert (r in out) == expected, f"wrong result for {q!r}: {r['title']}"


def test_answer_key():
    assert search(RECIPES, "") == GOLDEN, "empty search must equal the list saved before the change"


def test_examples():
    titles = lambda q: [r["title"] for r in search(RECIPES, q)]
    assert titles("pasta") == ["Pasta Carbonara", "Pasta Arrabbiata", "Pasta al Limone"], titles("pasta")
    assert titles("PASTA") == titles("pasta"), "search must ignore capital letters"
    assert titles("tomato") == ["Pasta Arrabbiata", "Shakshuka"], titles("tomato")


if __name__ == "__main__":
    for test in (test_answer_key, test_examples, test_properties):
        test()
        print("PASS", test.__name__)
