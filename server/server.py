"""Localhost-only HTTP server (stdlib)."""

from __future__ import annotations

import json
import mimetypes
import posixpath
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

from server.api import handle_api


class DebForgeServer:
    def __init__(self, context: dict[str, Any]) -> None:
        self.context = context
        handler = _make_handler(context)
        self.httpd = ThreadingHTTPServer(("127.0.0.1", int(context["port"])), handler)
        self.httpd.allow_reuse_address = True

    def serve_forever(self) -> None:
        self.httpd.serve_forever()


def _make_handler(context: dict[str, Any]):
    web_root: Path = Path(context["web_root"]).resolve()
    token: str = context["token"]

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt: str, *args: Any) -> None:
            # Quiet console — progress belongs in the UI.
            return

        def _client_ok(self) -> bool:
            host = self.client_address[0]
            return host in ("127.0.0.1", "::1", "localhost")

        def _token_ok(self) -> bool:
            hdr = self.headers.get("X-DebForge-Token") or self.headers.get("X-WinForge-Token") or ""
            if hdr and hdr == token:
                return True
            # Static pages may pass ?token= for the first load only; API must use header.
            qs = urlparse(self.path).query
            for part in qs.split("&"):
                if part.startswith("token=") and part[6:] == token:
                    return True
            return False

        def _send_bytes(self, status: int, body: bytes, content_type: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def _send_json(self, status: int, payload: dict) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def do_OPTIONS(self) -> None:  # noqa: N802
            # No CORS for foreign origins — refuse preflight.
            self.send_response(403)
            self.end_headers()

        def do_GET(self) -> None:  # noqa: N802
            self._dispatch("GET")

        def do_POST(self) -> None:  # noqa: N802
            self._dispatch("POST")

        def _dispatch(self, method: str) -> None:
            if not self._client_ok():
                self._send_json(403, {"error": "Localhost only."})
                return

            parsed = urlparse(self.path)
            path = unquote(parsed.path)

            if path.startswith("/api/"):
                if not self._token_ok():
                    self._send_json(401, {"error": "Missing or invalid session token."})
                    return
                status, payload = handle_api(self, context, method, self.path)
                self._send_json(status, payload)
                return

            if method != "GET":
                self._send_json(405, {"error": "Use GET"})
                return

            self._serve_static(path)

        def _serve_static(self, path: str) -> None:
            if path in ("", "/"):
                path = "/index.html"
            # Normalize and block traversal.
            rel = posixpath.normpath(path.lstrip("/"))
            if rel.startswith("..") or rel.startswith("/") or "\\" in rel:
                self._send_json(404, {"error": "Not found"})
                return
            file_path = (web_root / rel).resolve()
            try:
                file_path.relative_to(web_root)
            except ValueError:
                self._send_json(404, {"error": "Not found"})
                return
            if not file_path.is_file():
                self._send_json(404, {"error": "Not found"})
                return
            data = file_path.read_bytes()
            ctype = mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"
            if file_path.suffix.lower() == ".js":
                ctype = "application/javascript; charset=utf-8"
            elif file_path.suffix.lower() == ".css":
                ctype = "text/css; charset=utf-8"
            elif file_path.suffix.lower() == ".html":
                ctype = "text/html; charset=utf-8"
            self._send_bytes(200, data, ctype)

    return Handler
