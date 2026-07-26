"""Already-installed detection — PATH, dpkg, flatpak."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Any

from server.catalog import load_catalog
from server.common import read_json, write_json


def _run(cmd: list[str], timeout: float = 8.0) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        out = (proc.stdout or "") + (proc.stderr or "")
        return proc.returncode, out
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        return 127, ""


def _dpkg_installed(package: str) -> bool:
    code, out = _run(["dpkg-query", "-W", "-f=${Status}", package], timeout=5)
    return code == 0 and "install ok installed" in out


def _flatpak_installed(app_id: str) -> bool:
    code, out = _run(["flatpak", "info", app_id], timeout=8)
    return code == 0 and app_id in out


def _cmd_on_path(cmd: str) -> bool:
    if not cmd:
        return False
    return shutil.which(cmd) is not None


def detect_app(app: dict) -> dict[str, Any]:
    detect = app.get("detect") or {}
    reasons: list[str] = []

    cmd = str(detect.get("cmd") or "")
    if cmd and _cmd_on_path(cmd):
        reasons.append(f"cmd:{cmd}")

    for pkg in detect.get("packages") or app.get("packages") or []:
        pkg = str(pkg)
        if pkg and _dpkg_installed(pkg):
            reasons.append(f"dpkg:{pkg}")
            break

    flatpak_id = str(detect.get("flatpak") or app.get("id") or "")
    if app.get("kind") == "flatpak" and flatpak_id and _flatpak_installed(flatpak_id):
        reasons.append(f"flatpak:{flatpak_id}")

    path_hint = str(detect.get("path") or "")
    if path_hint and Path(path_hint).expanduser().exists():
        reasons.append(f"path:{path_hint}")

    installed = bool(reasons)
    return {
        "installed": installed,
        "reasons": reasons,
        "version": None,
    }


def scan_installed(catalog_dir: Path) -> dict[str, Any]:
    catalog = load_catalog(catalog_dir)
    apps: dict[str, Any] = {}
    for app in catalog["apps"]:
        apps[app["key"]] = detect_app(app)
    return {"apps": apps, "scannedAt": __import__("datetime").datetime.utcnow().isoformat() + "Z"}


def get_installed_state(context: dict, refresh: bool = False) -> dict[str, Any]:
    cache_path = Path(context["state_dir"]) / "installed.json"
    if not refresh:
        cached = read_json(cache_path)
        if isinstance(cached, dict) and cached.get("apps"):
            return cached

    state = scan_installed(Path(context["catalog_dir"]))
    write_json(cache_path, state)
    return state
