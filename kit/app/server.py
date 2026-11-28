"""Recipe app. Standard library only. Usage: python app/server.py [port]  (0 = free port)."""
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from search import search

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("RECIPES_FILE", ROOT / "data" / "recipes.json"))
LOCK = threading.Lock()
MAX_BODY = 10_000                      # a 200-character title fits, also when JSON escapes each character


def load():
    return json.loads(DATA.read_text(encoding="utf-8"))


def add(title):
    """Write to disk BEFORE the server acknowledges. Atomic replace: a kill leaves the old or the new file."""
    with LOCK:
        recipes = load()
        recipe = {"id": max((r["id"] for r in recipes), default=0) + 1, "title": title, "ingredients": []}
        tmp = DATA.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(recipes + [recipe], f)
            f.flush()
            os.fsync(f.fileno())
        for attempt in range(50):  # Windows refuses os.replace while another process has the file open
            try:
                os.replace(tmp, DATA)
                return recipe
            except PermissionError:
                if attempt == 49:
                    raise
                threading.Event().wait(0.01)


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/":
            self.reply(200, (ROOT / "app" / "index.html").read_bytes(), "text/html; charset=utf-8")
        elif url.path == "/api/recipes":
            with LOCK:
                recipes = load()
            self.reply(200, search(recipes, parse_qs(url.query).get("q", [""])[0]))
        else:
            self.reply(404, {"error": "not found"})

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 <= length <= MAX_BODY:      # check BEFORE reading: a negative length reads without limit
                return self.reply(413, {"error": "request too large"})
            body = json.loads(self.rfile.read(length))
            title = body["title"].strip()
            if not 0 < len(title) <= 200:
                raise ValueError
        except (ValueError, KeyError, TypeError, AttributeError):
            return self.reply(400, {"error": "title must be 1-200 characters"})
        self.reply(201, add(title))

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 8000), Handler)
    print(server.server_address[1], flush=True)
    server.serve_forever()
