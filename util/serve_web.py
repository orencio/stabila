"""Preview only the Stabila PWA and its annual data on the loopback interface."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
ASSETS = {
    "html/index.html": "text/html; charset=utf-8",
    "html/manifest.webmanifest": "application/manifest+json",
    "html/sw.js": "text/javascript; charset=utf-8",
    "html/icon-192.png": "image/png",
    "html/icon-512.png": "image/png",
    "data/depreciation.csv": "text/csv; charset=utf-8",
}


class CalculatorHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        route = urlsplit(self.path).path
        if route in ("/", "/html"):
            self.send_response(302)
            self.send_header("Location", "/html/")
            self.end_headers()
            return
        name = "html/index.html" if route == "/html/" else route.removeprefix("/")
        path = ROOT / name
        if name not in ASSETS or path.is_symlink() or path.parent.is_symlink():
            self.send_error(404)
            return
        try:
            content = path.read_bytes()
        except OSError:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", ASSETS[name])
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(content)


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 8000), CalculatorHandler) as server:
        print("Stabila at http://127.0.0.1:8000/html/ (Ctrl+C to stop)", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
