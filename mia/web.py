"""Loopback-only dashboard. Same-origin writes, no arbitrary command execution."""
import json
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from contextlib import closing
from . import access, factory as f
from .config import ROOT, read
from .tracing import operation


def server(port):
    key = secrets.token_urlsafe(32)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            # Do not log request URLs, headers, or dashboard polling noise.
            pass

        def trusted(self):
            return access.origin(self.headers, self.server.server_port)

        def respond(self, data, mime="application/json"):
            self.send_response(200)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-MIA-Access", "v1")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; "
                             "style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            origin = self.trusted()
            if not origin:
                return self.send_error(403)
            if self.path == "/":
                gate = access.gateway() if origin.startswith("https://") else None
                logout = '<a href="/ngrok/logout">Esci da ngrok</a>' if gate and gate["provider"] == "ngrok" else ""
                html = (ROOT / "index.html").read_text().replace("__KEY__", key).replace("<!--LOGOUT-->", logout)
                self.respond(html.encode(), "text/html")
            elif self.path == "/state":
                with closing(f.database()) as db:
                    data = f.report(db, read())
                    data["auto"] = getattr(self.server, "auto", False)
                    self.respond(json.dumps(data).encode())
            else:
                self.send_error(404)

        def do_POST(self):
            origin = self.trusted()
            if not origin or self.headers.get_all("Origin", []) != [origin] or not (
                self.path in ("/pause", "/resume") and self.headers.get("X-MIA") == key
            ):
                return self.send_error(403)
            with operation("web." + self.path[1:]), closing(f.database()) as db:
                f.switch(db, self.path == "/pause")
            self.respond(b"{}")

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def serve(port, auto, interval, verbose=False):
    import time
    srv = server(port)
    srv.auto = auto

    def poll():
        with closing(f.database()) as db:
            while True:
                try:
                    with operation("cycle", verbose):
                        c = read()
                        (f.tick if auto else f.sync)(db, c)
                except Exception as exc:
                    print("Errore di polling:", type(exc).__name__, flush=True)
                time.sleep(interval)

    Thread(target=poll, daemon=True).start()
    print(f"http://127.0.0.1:{srv.server_port} • auto={auto}", flush=True)
    srv.serve_forever()
