"""Read-only local dashboard. No external services or raw event inputs."""
from __future__ import annotations

from collections import deque
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path("/app/web")
LOG = Path("/var/lib/honeysec/events.jsonl")
MAX_EVENTS = 200
SAFE_KEYS = {"schema", "event_id", "timestamp", "sensor", "service", "event_type",
             "severity", "source_ip", "source_port", "destination_ip", "destination_port",
             "opencanary_logtype", "source_transport"}


def read_events(path=LOG, limit=MAX_EVENTS):
    # Read bounded rotated files newest last. Each file is size-limited by the sensor.
    result = deque(maxlen=limit)
    for filename in [Path(str(path) + "." + str(i)) for i in range(4, 0, -1)] + [path]:
        try:
            with filename.open(encoding="utf-8") as stream:
                for line in stream:
                    try:
                        event = json.loads(line)
                    except (ValueError, UnicodeError):
                        continue
                    if isinstance(event, dict) and event.get("schema") == "honeysec.v1":
                        result.append({k: v for k, v in event.items() if k in SAFE_KEYS})
        except FileNotFoundError:
            continue
    return list(reversed(result))


class Handler(BaseHTTPRequestHandler):
    # The public API accepts no requests containing credentials or mutable actions.
    def log_message(self, format, *args):
        pass

    def send(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'self'; script-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get("Host", "").split(":")[0] not in ("127.0.0.1", "localhost", "dashboard"):
            return self.send(403, b"Local dashboard only.", "text/plain")
        if self.path == "/health":
            ok = LOG.is_file()
            return self.send(200 if ok else 503, b"ready" if ok else b"sensor log unavailable", "text/plain")
        if self.path == "/api/events":
            try:
                body = json.dumps({"events": read_events(), "limit": MAX_EVENTS}).encode()
                return self.send(200, body, "application/json")
            except OSError:
                return self.send(503, b'{"error":"Sensor log unavailable"}', "application/json")
        files = {"/": ("index.html", "text/html; charset=utf-8"),
                 "/style.css": ("style.css", "text/css"),
                 "/app.js": ("app.js", "text/javascript")}
        if self.path in files:
            name, mime = files[self.path]
            return self.send(200, (ROOT/name).read_bytes(), mime)
        self.send(404, b"Not found", "text/plain")


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8088), Handler).serve_forever()
