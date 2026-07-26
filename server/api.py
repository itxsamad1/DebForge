"""HTTP API handlers — catalog, installed, install, job poll, open."""

from __future__ import annotations

import json
import re
import webbrowser
from typing import Any
from urllib.parse import parse_qs

from server.catalog import get_app, load_catalog, resolve_install_plan
from server.common import sanitize_options
from server.detect import get_installed_state
from server.distro import refuse_non_debian
from server.jobs import create_job, get_job_state


def _json_body(handler) -> Any:
    length = int(handler.headers.get("Content-Length") or 0)
    if length <= 0:
        return None
    if length > 1_000_000:
        return None
    raw = handler.rfile.read(length)
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None


def _query(handler) -> dict[str, list[str]]:
    return parse_qs(handler.path.split("?", 1)[1] if "?" in handler.path else "")


def handle_api(handler, context: dict, method: str, path: str) -> tuple[int, dict]:
    raw_path = path.split("?", 1)[0].rstrip("/")
    route = raw_path.lower()

    if route == "/api/catalog":
        if method != "GET":
            return 405, {"error": "Use GET"}
        catalog = load_catalog(context["catalog_dir"])
        distro = context.get("distro") or {}
        warning = refuse_non_debian(distro)
        return 200, {
            "categories": catalog["categories"],
            "presets": catalog["presets"],
            "apps": catalog["apps"],
            "elevated": bool(context.get("elevated")),
            "distro": distro,
            "supported": bool(distro.get("supported")),
            "warning": warning,
            "aptFound": True,  # assumed on target; UI still works on Windows host
        }

    if route == "/api/installed":
        if method != "GET":
            return 405, {"error": "Use GET"}
        qs = _query(handler)
        refresh = (qs.get("refresh") or ["0"])[0] == "1"
        return 200, get_installed_state(context, refresh=refresh)

    if route == "/api/install":
        if method != "POST":
            return 405, {"error": "Use POST"}
        body = _json_body(handler)
        if not isinstance(body, dict):
            return 400, {"error": "Expected a JSON body."}
        keys = [k for k in (body.get("apps") or []) if isinstance(k, str)]
        if not keys:
            return 400, {"error": "Select at least one app."}
        if len(keys) > 200:
            return 400, {"error": "Too many apps in one batch."}

        plan = resolve_install_plan(context["catalog_dir"], keys)
        if not plan["steps"]:
            return 400, {
                "error": "None of the requested apps are in the catalog.",
                "unknown": plan["unknown"],
            }

        options = sanitize_options(body.get("options"))
        job = create_job(context, plan, options)
        if not job["started"]:
            return 403, {
                "error": "Privilege approval was declined, so nothing was installed.",
                "detail": job.get("error"),
                "jobId": job.get("jobId"),
            }
        return 200, {
            "jobId": job["jobId"],
            "needsElevation": job["needsElevation"],
            "steps": [{"key": s["key"], "name": s["name"], "kind": s["kind"]} for s in plan["steps"]],
            "unknown": plan["unknown"],
        }

    job_match = re.fullmatch(r"/api/job/([^/]+)", raw_path, flags=re.IGNORECASE)
    if job_match:
        if method != "GET":
            return 405, {"error": "Use GET"}
        qs = _query(handler)
        since_raw = (qs.get("since") or [""])[0]
        since: list[int] = []
        for part in since_raw.split(","):
            part = part.strip()
            if part.isdigit():
                since.append(int(part))
        # Keep original case — Linux job dirs are case-sensitive.
        job_id = raw_path.rsplit("/", 1)[-1]
        state = get_job_state(context, job_id, since=since)
        if state is None:
            return 404, {"error": "Unknown job."}
        return 200, state

    if route == "/api/open":
        if method != "POST":
            return 405, {"error": "Use POST"}
        body = _json_body(handler) or {}
        key = str(body.get("app") or "")
        app = get_app(context["catalog_dir"], key)
        if not app:
            return 404, {"error": "Unknown app."}
        url = app.get("url") or ""
        if not url.startswith("https://"):
            return 400, {"error": "That app has no download page."}
        try:
            webbrowser.open(url)
        except Exception:
            pass
        return 200, {"opened": url}

    return 404, {"error": f"No route for {path}"}
