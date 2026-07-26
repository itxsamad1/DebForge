#!/usr/bin/env python3
"""DebForge launcher: mint a session token, start the localhost server, open the browser."""

from __future__ import annotations

import argparse
import json
import os
import secrets
import socket
import sys
import webbrowser
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from server.common import ensure_dir, write_json
from server.distro import detect_distro
from server.server import DebForgeServer


DEFAULT_PORT = 47114
PORT_RANGE = range(47114, 47145)


def find_free_port(preferred: int = 0) -> int:
    candidates = list(PORT_RANGE)
    if preferred > 0:
        candidates = [preferred] + [p for p in candidates if p != preferred]
    for port in candidates:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise RuntimeError(f"Could not find a free port in {PORT_RANGE.start}-{PORT_RANGE.stop - 1}.")


def main() -> int:
    parser = argparse.ArgumentParser(description="DebForge — Debian-family one-click setup")
    parser.add_argument("--port", type=int, default=0, help="Listen port (default: first free in 47114-47144)")
    parser.add_argument("--no-browser", action="store_true", help="Do not open a browser")
    args = parser.parse_args()

    distro = detect_distro()
    port = find_free_port(args.port)
    token = secrets.token_urlsafe(32)

    state_dir = ROOT / "state"
    ensure_dir(state_dir)
    ensure_dir(state_dir / "jobs")

    session_path = state_dir / "session.json"
    write_json(
        session_path,
        {
            "token": token,
            "port": port,
            "pid": os.getpid(),
            "startedAt": datetime.now(timezone.utc).isoformat(),
            "distro": distro,
        },
    )

    url = f"http://127.0.0.1:{port}/?token={token}"

    print()
    print("  DebForge")
    print("  One-click Debian desktop setup")
    print()
    print(f"  URL   {url}")
    if distro.get("supported"):
        print(f"  Distro {distro.get('pretty', distro.get('id', 'unknown'))}")
    else:
        print(f"  Distro {distro.get('pretty', distro.get('id', 'unknown'))} (not Ubuntu/Kali/Parrot — installs may fail)")
    if os.geteuid() == 0 if hasattr(os, "geteuid") else False:
        print("  Mode  root (no sudo prompts during install)")
    else:
        print("  Mode  normal user (one sudo prompt per install batch)")
    print("  Stop  Ctrl+C in this window")
    print()

    if not args.no_browser:
        try:
            webbrowser.open(url)
        except Exception:
            pass

    context = {
        "root": ROOT,
        "web_root": ROOT / "web",
        "catalog_dir": ROOT / "catalog",
        "state_dir": state_dir,
        "jobs_dir": state_dir / "jobs",
        "token": token,
        "port": port,
        "distro": distro,
        "elevated": bool(hasattr(os, "geteuid") and os.geteuid() == 0),
    }

    try:
        DebForgeServer(context).serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        try:
            session_path.unlink(missing_ok=True)
        except Exception:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
