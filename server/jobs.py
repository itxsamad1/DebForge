"""Install job creation and privileged runner launch."""

from __future__ import annotations

import os
import secrets
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from server.common import ensure_dir, write_json


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_job_id() -> str:
    # Lowercase only — some proxies/clients normalize URL case.
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S").lower() + "-" + secrets.token_hex(4)


def create_job(context: dict, plan: dict, options: dict) -> dict[str, Any]:
    job_id = new_job_id()
    job_dir = Path(context["jobs_dir"]) / job_id
    ensure_dir(job_dir)
    ensure_dir(job_dir / "logs")

    steps_meta = []
    for i, step in enumerate(plan["steps"]):
        steps_meta.append(
            {
                "index": i,
                "key": step["key"],
                "name": step["name"],
                "kind": step["kind"],
                "state": "pending",
                "percent": 0,
                "phase": "starting",
                "message": "",
            }
        )

    status = {
        "jobId": job_id,
        "state": "starting",
        "createdAt": _now(),
        "startedAt": None,
        "finishedAt": None,
        "steps": steps_meta,
        "summary": None,
        "error": None,
    }
    write_json(job_dir / "plan.json", {"steps": plan["steps"], "options": options, "unknown": plan.get("unknown") or []})
    write_json(job_dir / "status.json", status)
    write_json(job_dir / "options.json", options)

    started, error = launch_runner(context, job_id, job_dir)
    return {
        "jobId": job_id,
        "started": started,
        "error": error,
        "needsElevation": not context.get("elevated", False),
    }


def launch_runner(context: dict, job_id: str, job_dir: Path) -> tuple[bool, str | None]:
    root = Path(context["root"])
    runner = root / "server" / "run_job.py"
    python = sys.executable or "python3"

    env = os.environ.copy()
    env["DEBFORGE_ROOT"] = str(root)
    env["DEBFORGE_JOB_ID"] = job_id
    env["DEBFORGE_JOB_DIR"] = str(job_dir)
    env["DEBIAN_FRONTEND"] = "noninteractive"

    # Already root — run directly detached.
    if context.get("elevated"):
        return _spawn([python, str(runner), "--job-dir", str(job_dir)], env, job_dir)

    # Prefer sudo -n if already authenticated; otherwise sudo -v then spawn.
    # On desktop, `sudo` will prompt in the terminal that launched DebForge.
    try:
        probe = subprocess.run(
            ["sudo", "-n", "true"],
            capture_output=True,
            timeout=5,
            check=False,
        )
        if probe.returncode != 0:
            # Interactive credential cache (one prompt for the batch).
            auth = subprocess.run(["sudo", "-v"], timeout=120, check=False)
            if auth.returncode != 0:
                _fail_job(job_dir, "sudo approval was declined or timed out.")
                return False, "sudo approval was declined or timed out."
    except FileNotFoundError:
        _fail_job(job_dir, "sudo was not found. Run as root or install sudo.")
        return False, "sudo was not found."
    except subprocess.TimeoutExpired:
        _fail_job(job_dir, "sudo prompt timed out.")
        return False, "sudo prompt timed out."

    return _spawn(["sudo", "-n", "-E", python, str(runner), "--job-dir", str(job_dir)], env, job_dir)


def _spawn(cmd: list[str], env: dict, job_dir: Path) -> tuple[bool, str | None]:
    log_path = job_dir / "runner.log"
    try:
        with log_path.open("a", encoding="utf-8") as log_fh:
            # Detach so the HTTP server stays responsive.
            kwargs: dict[str, Any] = {
                "stdout": log_fh,
                "stderr": subprocess.STDOUT,
                "env": env,
                "cwd": str(Path(env["DEBFORGE_ROOT"])),
            }
            if os.name != "nt":
                kwargs["start_new_session"] = True
            elif hasattr(subprocess, "CREATE_NEW_PROCESS_GROUP"):
                kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
            subprocess.Popen(cmd, **kwargs)
        return True, None
    except Exception as exc:
        _fail_job(job_dir, str(exc))
        return False, str(exc)


def _fail_job(job_dir: Path, message: str) -> None:
    from server.common import read_json

    status = read_json(job_dir / "status.json", {}) or {}
    status["state"] = "failed"
    status["error"] = message
    status["finishedAt"] = _now()
    write_json(job_dir / "status.json", status)


def get_job_state(context: dict, job_id: str, since: list[int] | None = None) -> dict | None:
    from server.common import read_json

    if not job_id or "/" in job_id or "\\" in job_id or ".." in job_id:
        return None
    job_dir = Path(context["jobs_dir"]) / job_id
    status = read_json(job_dir / "status.json")
    if not isinstance(status, dict):
        return None

    since = since or []
    steps_out = []
    for i, step in enumerate(status.get("steps") or []):
        log_path = job_dir / "logs" / f"{step.get('key', i)}.log"
        offset = since[i] if i < len(since) else 0
        chunk = ""
        next_offset = offset
        if log_path.is_file():
            data = log_path.read_bytes()
            if offset < 0:
                offset = 0
            if offset > len(data):
                offset = len(data)
            chunk = data[offset:].decode("utf-8", errors="replace")
            next_offset = len(data)
        entry = dict(step)
        entry["log"] = chunk
        entry["logOffset"] = next_offset
        steps_out.append(entry)

    return {
        "jobId": status.get("jobId", job_id),
        "state": status.get("state"),
        "createdAt": status.get("createdAt"),
        "startedAt": status.get("startedAt"),
        "finishedAt": status.get("finishedAt"),
        "error": status.get("error"),
        "summary": status.get("summary"),
        "steps": steps_out,
    }
