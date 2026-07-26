#!/usr/bin/env python3
"""Safe smoke test — validates catalog + exercises localhost API (no package installs)."""

from __future__ import annotations

import json
import os
import secrets
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def http_json(url: str, token: str, method: str = "GET", body: dict | None = None) -> tuple[int, dict]:
    data = None
    headers = {"X-DebForge-Token": token}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        payload = {}
        try:
            payload = json.loads(exc.read().decode("utf-8"))
        except Exception:
            pass
        return exc.code, payload


def main() -> int:
    print("== validate catalog ==")
    code = subprocess.call([sys.executable, str(ROOT / "tools" / "validate_catalog.py")])
    if code != 0:
        return code

    port = find_free_port()
    print(f"== start server on {port} ==")
    env = os.environ.copy()
    proc = subprocess.Popen(
        [sys.executable, str(ROOT / "start.py"), "--port", str(port), "--no-browser"],
        cwd=str(ROOT),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )

    # Wait for session.json
    session_path = ROOT / "state" / "session.json"
    token = ""
    for _ in range(50):
        if session_path.is_file():
            try:
                session = json.loads(session_path.read_text(encoding="utf-8"))
                if int(session.get("port") or 0) == port and session.get("token"):
                    token = session["token"]
                    break
            except Exception:
                pass
        if proc.poll() is not None:
            out = proc.stdout.read() if proc.stdout else ""
            print("server exited early:\n", out)
            return 1
        time.sleep(0.1)

    if not token:
        proc.terminate()
        print("FAIL: no session token")
        return 1

    base = f"http://127.0.0.1:{port}"
    failures = 0

    try:
        status, catalog = http_json(f"{base}/api/catalog", token)
        print(f"catalog -> {status}, apps={len(catalog.get('apps') or [])}")
        if status != 200 or not catalog.get("apps"):
            failures += 1

        # Bad token rejected
        status, _ = http_json(f"{base}/api/catalog", secrets.token_urlsafe(8))
        print(f"bad token -> {status}")
        if status != 401:
            failures += 1

        status, installed = http_json(f"{base}/api/installed", token)
        print(f"installed -> {status}, keys={len((installed.get('apps') or {}))}")
        if status != 200:
            failures += 1

        # Unknown app keys must not start a privileged job with real packages.
        # On Windows this will fail sudo — we only assert allowlist rejection for empty plan.
        status, body = http_json(
            f"{base}/api/install",
            token,
            method="POST",
            body={"apps": ["definitely-not-a-real-app-key"], "options": {}},
        )
        print(f"unknown install -> {status}")
        if status != 400:
            failures += 1

        # Static index
        req = urllib.request.Request(f"{base}/", headers={"X-DebForge-Token": token})
        with urllib.request.urlopen(req, timeout=5) as resp:
            html = resp.read().decode("utf-8", errors="replace")
            print(f"index -> {resp.status}, bytes={len(html)}")
            if resp.status != 200 or "DebForge" not in html:
                failures += 1

    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()

    if failures:
        print(f"FAIL: {failures} check(s)")
        return 1
    print("OK: smoke test passed (no packages installed)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
