"""Catalog loader — apps.json + presets.json allowlist."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from server.common import read_json

_CACHE: dict[str, Any] | None = None


def load_catalog(catalog_dir: Path, force: bool = False) -> dict[str, Any]:
    global _CACHE
    if _CACHE is not None and not force:
        return _CACHE

    apps_path = catalog_dir / "apps.json"
    presets_path = catalog_dir / "presets.json"
    apps_doc = read_json(apps_path, {"categories": [], "apps": []}) or {}
    presets_doc = read_json(presets_path, {"presets": []}) or {}

    apps = []
    by_key: dict[str, dict] = {}
    for raw in apps_doc.get("apps") or []:
        if not isinstance(raw, dict):
            continue
        key = str(raw.get("key") or "").strip()
        if not key or key in by_key:
            continue
        kind = str(raw.get("kind") or "apt").lower()
        if kind not in ("apt", "flatpak", "script", "manual"):
            kind = "apt"
        app = {
            "key": key,
            "name": str(raw.get("name") or key),
            "kind": kind,
            "category": str(raw.get("category") or "utilities"),
            "description": str(raw.get("description") or ""),
            "notes": str(raw.get("notes") or ""),
            "popular": bool(raw.get("popular")),
            "packages": list(raw.get("packages") or []),
            "id": str(raw.get("id") or ""),  # flatpak app id
            "command": str(raw.get("command") or ""),  # script name under catalog/scripts
            "url": str(raw.get("url") or ""),
            "after": [str(x) for x in (raw.get("after") or []) if x],
            "postInstall": [str(x) for x in (raw.get("postInstall") or []) if x],
            "preInstall": [str(x) for x in (raw.get("preInstall") or []) if x],
            "detect": raw.get("detect") if isinstance(raw.get("detect"), dict) else {},
        }
        apps.append(app)
        by_key[key] = app

    categories = []
    for cat in apps_doc.get("categories") or []:
        if isinstance(cat, dict) and cat.get("id"):
            categories.append(
                {
                    "id": str(cat["id"]),
                    "name": str(cat.get("name") or cat["id"]),
                    "icon": str(cat.get("icon") or ""),
                }
            )

    presets = []
    for preset in presets_doc.get("presets") or []:
        if not isinstance(preset, dict) or not preset.get("key"):
            continue
        keys = [str(k) for k in (preset.get("apps") or []) if k in by_key]
        presets.append(
            {
                "key": str(preset["key"]),
                "name": str(preset.get("name") or preset["key"]),
                "description": str(preset.get("description") or ""),
                "apps": keys,
            }
        )

    _CACHE = {
        "categories": categories,
        "apps": apps,
        "presets": presets,
        "by_key": by_key,
    }
    return _CACHE


def get_app(catalog_dir: Path, key: str) -> dict | None:
    return load_catalog(catalog_dir)["by_key"].get(key)


def resolve_install_plan(catalog_dir: Path, keys: list[str]) -> dict[str, Any]:
    catalog = load_catalog(catalog_dir)
    by_key: dict[str, dict] = catalog["by_key"]
    unknown: list[str] = []
    selected: list[str] = []
    seen: set[str] = set()

    for key in keys:
        if key not in by_key:
            unknown.append(key)
            continue
        if key not in seen:
            selected.append(key)
            seen.add(key)

    # Topological-ish ordering via `after` edges among the selected set.
    remaining = set(selected)
    ordered: list[str] = []
    while remaining:
        progressed = False
        for key in list(remaining):
            after = [a for a in by_key[key].get("after") or [] if a in remaining]
            if not after:
                ordered.append(key)
                remaining.remove(key)
                progressed = True
        if not progressed:
            # Cycle or missing deps — append rest in original order.
            for key in selected:
                if key in remaining:
                    ordered.append(key)
                    remaining.remove(key)
            break

    steps = []
    for key in ordered:
        app = by_key[key]
        steps.append(
            {
                "key": key,
                "name": app["name"],
                "kind": app["kind"],
                "packages": app.get("packages") or [],
                "id": app.get("id") or "",
                "command": app.get("command") or "",
                "url": app.get("url") or "",
                "preInstall": app.get("preInstall") or [],
                "postInstall": app.get("postInstall") or [],
            }
        )

    return {"steps": steps, "unknown": unknown}
