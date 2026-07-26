#!/usr/bin/env python3
"""Validate DebForge catalog integrity (no installs)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from server.catalog import load_catalog


REQUIRED_KINDS = {"apt", "flatpak", "script", "manual"}


def main() -> int:
    catalog_dir = ROOT / "catalog"
    errors: list[str] = []

    apps_path = catalog_dir / "apps.json"
    presets_path = catalog_dir / "presets.json"
    try:
        apps_doc = json.loads(apps_path.read_text(encoding="utf-8"))
        presets_doc = json.loads(presets_path.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"FAIL: cannot parse catalog JSON: {exc}")
        return 1

    catalog = load_catalog(catalog_dir, force=True)
    by_key = catalog["by_key"]
    keys = set(by_key)

    if len(catalog["apps"]) < 20:
        errors.append(f"too few apps ({len(catalog['apps'])})")

    cat_ids = {c["id"] for c in catalog["categories"]}
    for app in catalog["apps"]:
        key = app["key"]
        if app["category"] not in cat_ids:
            errors.append(f"{key}: unknown category {app['category']}")
        if app["kind"] not in REQUIRED_KINDS:
            errors.append(f"{key}: bad kind {app['kind']}")
        if app["kind"] == "apt" and not app["packages"]:
            errors.append(f"{key}: apt without packages")
        if app["kind"] == "flatpak" and not app["id"]:
            errors.append(f"{key}: flatpak without id")
        if app["kind"] == "script":
            cmd = app["command"]
            script = catalog_dir / "scripts" / f"{cmd}.sh"
            if not script.is_file():
                errors.append(f"{key}: missing script {script.name}")
        if app["kind"] == "manual" and not str(app.get("url") or "").startswith("https://"):
            errors.append(f"{key}: manual without https url")
        for dep in app.get("after") or []:
            if dep not in keys:
                errors.append(f"{key}: after references unknown {dep}")
        for post in app.get("postInstall") or []:
            path = catalog_dir / "postinstall" / f"{post}.sh"
            if not path.is_file():
                errors.append(f"{key}: missing postinstall {post}.sh")
        for pre in app.get("preInstall") or []:
            path = catalog_dir / "scripts" / f"{pre}.sh"
            if not path.is_file():
                errors.append(f"{key}: missing preInstall script {pre}.sh")

    for preset in presets_doc.get("presets") or []:
        for app_key in preset.get("apps") or []:
            if app_key not in keys:
                errors.append(f"preset {preset.get('key')}: unknown app {app_key}")

    # Ensure every .sh under scripts is referenced OR allowed as helper (all must be non-empty)
    for script in (catalog_dir / "scripts").glob("*.sh"):
        if script.stat().st_size < 20:
            errors.append(f"script too small: {script.name}")

    if errors:
        print(f"FAIL: {len(errors)} issue(s)")
        for err in errors:
            print(f"  - {err}")
        return 1

    print(f"OK: {len(catalog['apps'])} apps, {len(catalog['presets'])} presets, {len(catalog['categories'])} categories")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
