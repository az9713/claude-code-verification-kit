"""Search logic. A pure function, so property tests can call it directly."""


def search(recipes, query):
    """Return the recipes whose title or ingredients contain the query, in the original order."""
    needle = query.strip().casefold()
    if not needle:
        return list(recipes)
    return [r for r in recipes
            if any(needle in text.casefold() for text in [r["title"], *r["ingredients"]])]
