"""Distro detection via /etc/os-release — Ubuntu, Kali, Parrot only in v1."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any


SUPPORTED_IDS = {"ubuntu", "kali", "parrot"}
SUPPORTED_ID_LIKE = {"debian", "ubuntu"}


def _parse_os_release(path: Path) -> dict[str, str]:
    data: dict[str, str] = {}
    if not path.is_file():
        return data
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        value = value.strip().strip('"').strip("'")
        data[key] = value
    return data


def detect_distro(os_release: Path | None = None) -> dict[str, Any]:
    path = os_release or Path("/etc/os-release")
    fields = _parse_os_release(path)
    distro_id = (fields.get("ID") or "").lower()
    id_like = (fields.get("ID_LIKE") or "").lower().split()
    pretty = fields.get("PRETTY_NAME") or fields.get("NAME") or distro_id or "unknown"
    version = fields.get("VERSION_ID") or fields.get("VERSION") or ""

    supported = distro_id in SUPPORTED_IDS
    debian_like = supported or ("debian" in id_like) or ("ubuntu" in id_like) or distro_id == "debian"

    # On Windows/dev hosts there is no os-release — mark as unsupported but keep server usable.
    if not fields and os.name == "nt":
        return {
            "id": "windows-host",
            "pretty": "Windows (dev host — installs require Linux)",
            "version": "",
            "idLike": [],
            "supported": False,
            "debianLike": False,
            "fields": {},
        }

    return {
        "id": distro_id or "unknown",
        "pretty": pretty,
        "version": version,
        "idLike": id_like,
        "supported": supported,
        "debianLike": debian_like,
        "fields": fields,
    }


def refuse_non_debian(distro: dict[str, Any]) -> str | None:
    """Return a user-facing warning, or None if OK to attempt installs."""
    if distro.get("supported"):
        return None
    if distro.get("debianLike"):
        return (
            f"{distro.get('pretty')} looks Debian-like but is not Ubuntu/Kali/Parrot. "
            "DebForge v1 only targets those three — proceed at your own risk."
        )
    return (
        f"{distro.get('pretty')} is not a supported DebForge target. "
        "Use Ubuntu, Kali Linux, or Parrot OS."
    )
