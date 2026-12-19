"""Tiny stdlib web server: GET / -> UI, POST /api/chat -> yojana.session.step."""
import json, os, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from .session import step

STATIC = os.path.join(os.path.dirname(__file__), "static", "index.html")


class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype):
        self.send_response(code); self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            with open(STATIC, "rb") as fh: body = fh.read()
            self._send(200, body, "text/html; charset=utf-8")
        else: self._send(404, b"not found", "text/plain")

    def do_POST(self):
        if self.path != "/api/chat": return self._send(404, b"not found", "text/plain")
        try:
            n = int(self.headers.get("Content-Length", 0))
            d = json.loads(self.rfile.read(n) or b"{}")
            out = step(d.get("facts"), d.get("text", ""), d.get("asked"), d.get("lang", "en"))
            self._send(200, json.dumps(out, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")
        except Exception as e:
            self._send(400, json.dumps({"error": str(e)}).encode(), "application/json")

    def log_message(self, *a): pass


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"Open http://localhost:{port}"); ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()


if __name__ == "__main__":
    main()
