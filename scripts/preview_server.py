#!/usr/bin/env python3
"""Local preview server with a save endpoint for the private editor.

Binds to localhost only. GitHub Pages never runs this.
"""

from __future__ import annotations

import json
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
HOST = "127.0.0.1"
PORT = int(os.environ.get("PORT", "8741"))

ALLOWED_PREFIXES = (
    "content/",
    "assets/",
    "making/",
    "writing/",
    "building/",
    "now/",
    "about/",
)


def safe_path(rel: str) -> Path:
    rel = rel.replace("\\", "/").lstrip("/")
    if ".." in Path(rel).parts:
        raise ValueError("invalid path")
    if not rel.startswith(ALLOWED_PREFIXES):
        raise ValueError("path not allowed")
    path = (ROOT / rel).resolve()
    if ROOT not in path.parents and path != ROOT:
        raise ValueError("path escaped root")
    return path


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, fmt, *args):
        print("[%s] %s" % (self.log_date_time_string(), fmt % args))

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path != "/__save":
            self.send_error(404)
            return
        if self.client_address[0] not in ("127.0.0.1", "::1"):
            self.send_error(403)
            return
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length)
        try:
            payload = json.loads(raw.decode("utf-8"))
            written = []
            for item in payload.get("files") or []:
                path = safe_path(item["path"])
                path.parent.mkdir(parents=True, exist_ok=True)
                if "base64" in item:
                    import base64

                    path.write_bytes(base64.b64decode(item["base64"]))
                else:
                    path.write_text(item.get("text") or "", encoding="utf-8")
                written.append(item["path"])
            deleted = []
            for rel in payload.get("deletes") or []:
                path = safe_path(rel)
                if path.exists():
                    path.unlink()
                    deleted.append(rel)
                    parent = path.parent
                    if parent != ROOT and parent.exists() and not any(parent.iterdir()):
                        parent.rmdir()
        except Exception as err:
            body = json.dumps({"ok": False, "error": str(err)}).encode("utf-8")
            self.send_response(400)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        body = json.dumps({"ok": True, "written": written, "deleted": deleted}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Preview: http://{HOST}:{PORT}/")
    print(f"Editor:  http://{HOST}:{PORT}/edit/")
    server.serve_forever()


if __name__ == "__main__":
    main()
