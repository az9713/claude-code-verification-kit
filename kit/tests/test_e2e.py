"""End-to-end test: a real browser types into the real app. Usage: python tests/test_e2e.py [screenshot.png]"""
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
from appserver import running  # noqa: E402

PASTA = ["Pasta Carbonara", "Pasta Arrabbiata", "Pasta al Limone"]


def launch(p):
    """Use the Playwright browser. If it is not installed, use the Chrome or Edge on this machine."""
    for channel in (None, "chrome", "msedge"):
        try:
            return p.chromium.launch(channel=channel)
        except Exception:
            if channel == "msedge":
                raise


def main(screenshot=None):
    with running() as url, sync_playwright() as p:
        browser = launch(p)
        page = browser.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(url)
        items = page.locator("#list li")
        expect(items).to_have_count(8)
        page.get_by_label("Search recipes").fill("pasta")
        expect(items).to_have_text(PASTA, timeout=3000)     # exactly these three, in this order
        if screenshot:
            page.screenshot(path=screenshot)
        page.get_by_label("Search recipes").fill("")
        expect(items).to_have_count(8, timeout=3000)
        assert not errors, errors
        browser.close()
    print("PASS e2e: typed 'pasta', saw exactly", PASTA)


if __name__ == "__main__":
    main(*sys.argv[1:])
