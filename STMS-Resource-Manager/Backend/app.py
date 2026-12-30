#!/usr/bin/env python3
"""
STMS Resource Manager Simulator - web app (runs on localhost, no installs needed).

    python app.py            -> http://localhost:8000
    python app.py 8080       -> http://localhost:8080  (different port)
Press Ctrl+C in the terminal to stop the server.
"""
import json
import mimetypes
import os
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import engine

BASE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.normpath(os.path.join(BASE, "..", "Frontend"))


class Handler(BaseHTTPRequestHandler):
    server_version = "STMS/1.0"

    def log_message(self, fmt, *args):
        sys.stderr.write("  %s - %s\n" % (self.address_string(), fmt % args))

    def _send(self, status, body, ctype):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status, obj):
        self._send(status, json.dumps(obj).encode("utf-8"), "application/json; charset=utf-8")

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/api/defaults":
            return self._json(200, engine.defaults())
        if path == "/":
            path = "/index.html"
        target = os.path.normpath(os.path.join(WEB, path.lstrip("/")))
        if not target.startswith(WEB + os.sep) or not os.path.isfile(target):
            return self._send(404, b"Not found", "text/plain")
        ctype = mimetypes.guess_type(target)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript",):
            ctype += "; charset=utf-8"
        with open(target, "rb") as f:
            self._send(200, f.read(), ctype)

    def do_POST(self):
        if self.path != "/api/run":
            return self._send(404, b"Not found", "text/plain")
        try:
            length = int(self.headers.get("Content-Length", 0))
            inp = json.loads(self.rfile.read(length) or b"{}")
        except (ValueError, json.JSONDecodeError):
            return self._json(400, {"errors": ["The request was not valid JSON."]})
        try:
            result = engine.run(inp)
        except Exception as exc:          # keep the server alive on bad input
            return self._json(400, {"errors": [f"Could not run the simulation: {exc}"]})
        self._json(400 if result["errors"] else 200, result)


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except OSError:
        print(f"Port {port} is already in use. Try another one, e.g.:  python app.py {port + 1}")
        sys.exit(1)
    url = f"http://localhost:{port}"
    print(f"STMS Resource Manager is running at {url}")
    print("Press Ctrl+C to stop.")
    threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
