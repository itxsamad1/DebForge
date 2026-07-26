#!/usr/bin/env python3
"""Privileged install runner — apt / flatpak / curated scripts + postinstall."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Allow `python server/run_job.py` from repo root.
ROOT = Path(os.environ.get("DEBFORGE_ROOT") or Path(__file__).resolve().parent.parent)
sys.path.insert(0, str(ROOT))

from server.common import append_log, ensure_dir, read_json, write_json


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class JobRunner:
    def __init__(self, job_dir: Path) -> None:
        self.job_dir = job_dir
        self.plan = read_json(job_dir / "plan.json") or {}
        self.options = read_json(job_dir / "options.json") or self.plan.get("options") or {}
        self.status = read_json(job_dir / "status.json") or {}
        self.root = ROOT
        self.catalog = self.root / "catalog"
        ensure_dir(job_dir / "logs")

    def run(self) -> int:
        steps = self.plan.get("steps") or []
        self.status["state"] = "running"
        self.status["startedAt"] = utc_now()
        self._save_status()

        ok = 0
        failed = 0
        manual = 0
        results: list[dict[str, Any]] = []

        # Bootstrap Flatpak once if any flatpak step is present.
        if any(s.get("kind") == "flatpak" for s in steps):
            self._ensure_flatpak()

        for i, step in enumerate(steps):
            key = step.get("key") or f"step-{i}"
            self._set_step(i, state="running", phase="starting", percent=5, message="Starting")
            log_path = self.job_dir / "logs" / f"{key}.log"
            try:
                kind = step.get("kind") or "apt"
                if kind == "manual":
                    self._log(log_path, f"Manual step — open: {step.get('url')}")
                    self._set_step(i, state="manual", phase="done", percent=100, message="Manual download")
                    manual += 1
                    results.append({"key": key, "ok": True, "manual": True})
                    continue

                for pre in step.get("preInstall") or []:
                    self._set_step(i, phase="resolving", percent=12, message=f"Pre: {pre}")
                    # Vendor repo / bootstrap scripts live under catalog/scripts/.
                    self._run_named_script(pre, log_path)

                if kind == "apt":
                    self._install_apt(step, i, log_path)
                elif kind == "flatpak":
                    self._install_flatpak(step, i, log_path)
                elif kind == "script":
                    self._install_script(step, i, log_path)
                else:
                    raise RuntimeError(f"Unknown kind: {kind}")

                for post in step.get("postInstall") or []:
                    self._set_step(i, phase="installing", percent=92, message=f"Post: {post}")
                    self._run_postinstall(post, log_path)

                self._set_step(i, state="done", phase="done", percent=100, message="Done")
                ok += 1
                results.append({"key": key, "ok": True})
            except Exception as exc:
                self._log(log_path, f"ERROR: {exc}")
                self._set_step(i, state="failed", phase="done", percent=100, message=str(exc))
                failed += 1
                results.append({"key": key, "ok": False, "error": str(exc)})

        self.status["state"] = "failed" if failed else "finished"
        self.status["finishedAt"] = utc_now()
        self.status["summary"] = {
            "ok": ok,
            "failed": failed,
            "manual": manual,
            "results": results,
            "hint": "Open a new terminal so PATH and group changes apply.",
        }
        self._save_status()
        return 0 if failed == 0 else 1

    # ---- status helpers ----

    def _save_status(self) -> None:
        write_json(self.job_dir / "status.json", self.status)

    def _set_step(self, index: int, **fields: Any) -> None:
        steps = self.status.setdefault("steps", [])
        while len(steps) <= index:
            steps.append({})
        steps[index].update(fields)
        self._save_status()

    def _log(self, path: Path, line: str) -> None:
        append_log(path, line)

    def _stream(self, cmd: list[str], log_path: Path, env: dict | None = None) -> int:
        self._log(log_path, "$ " + " ".join(cmd))
        merged = os.environ.copy()
        if env:
            merged.update(env)
        merged.setdefault("DEBIAN_FRONTEND", "noninteractive")
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            env=merged,
        )
        assert proc.stdout is not None
        for line in proc.stdout:
            append_log(log_path, line.rstrip("\n"))
        return proc.wait()

    # ---- installers ----

    def _install_apt(self, step: dict, index: int, log_path: Path) -> None:
        packages = [str(p) for p in (step.get("packages") or []) if p]
        if not packages:
            raise RuntimeError("apt step has no packages")
        self._set_step(index, phase="resolving", percent=15, message="apt update")
        code = self._stream(["apt-get", "update", "-y"], log_path)
        if code != 0:
            self._log(log_path, "warning: apt-get update failed; continuing")
        self._set_step(index, phase="installing", percent=40, message="apt install")
        code = self._stream(
            ["apt-get", "install", "-y", "--no-install-recommends", *packages],
            log_path,
        )
        if code != 0:
            raise RuntimeError(f"apt-get install failed ({code}) for {packages}")

    def _ensure_flatpak(self) -> None:
        if shutil.which("flatpak"):
            # Ensure Flathub exists (system remote).
            subprocess.run(
                ["flatpak", "remote-add", "--if-not-exists", "flathub", "https://dl.flathub.org/repo/flathub.flatpakrepo"],
                check=False,
                capture_output=True,
            )
            return
        log_path = self.job_dir / "logs" / "_flatpak-bootstrap.log"
        self._log(log_path, "Bootstrapping flatpak + flathub")
        self._stream(["apt-get", "update", "-y"], log_path)
        code = self._stream(["apt-get", "install", "-y", "flatpak"], log_path)
        if code != 0:
            raise RuntimeError("Failed to install flatpak")
        self._stream(
            [
                "flatpak",
                "remote-add",
                "--if-not-exists",
                "flathub",
                "https://dl.flathub.org/repo/flathub.flatpakrepo",
            ],
            log_path,
        )

    def _install_flatpak(self, step: dict, index: int, log_path: Path) -> None:
        app_id = str(step.get("id") or "")
        if not app_id:
            raise RuntimeError("flatpak step missing id")
        self._set_step(index, phase="downloading", percent=30, message=app_id)
        # System install so one sudo batch covers GUI apps too.
        code = self._stream(
            ["flatpak", "install", "-y", "--noninteractive", "flathub", app_id],
            log_path,
        )
        if code != 0:
            raise RuntimeError(f"flatpak install failed for {app_id}")

    def _install_script(self, step: dict, index: int, log_path: Path) -> None:
        name = str(step.get("command") or "")
        if not name:
            raise RuntimeError("script step missing command")
        self._set_step(index, phase="installing", percent=35, message=name)
        self._run_named_script(name, log_path)

    def _run_named_script(self, name: str, log_path: Path) -> None:
        # Allowlist: only basename, no path traversal.
        safe = Path(name).name
        if safe != name or ".." in name:
            raise RuntimeError(f"invalid script name: {name}")
        script = self.catalog / "scripts" / f"{safe}.sh"
        if not script.is_file():
            raise RuntimeError(f"script not found: {safe}")
        env = {
            "DEBFORGE_ROOT": str(self.root),
            "DEBFORGE_OPTIONS_JSON": str(self.job_dir / "options.json"),
        }
        code = self._stream(["bash", str(script)], log_path, env=env)
        if code != 0:
            raise RuntimeError(f"script {safe} exited {code}")

    def _run_postinstall(self, name: str, log_path: Path) -> None:
        safe = Path(name).name
        script = self.catalog / "postinstall" / f"{safe}.sh"
        if not script.is_file():
            self._log(log_path, f"postinstall missing (skipped): {safe}")
            return
        env = {
            "DEBFORGE_ROOT": str(self.root),
            "DEBFORGE_OPTIONS_JSON": str(self.job_dir / "options.json"),
            "DEBFORGE_GIT_NAME": str(self.options.get("gitName") or ""),
            "DEBFORGE_GIT_EMAIL": str(self.options.get("gitEmail") or ""),
        }
        # VS Code extensions as newline list
        exts = self.options.get("vscodeExtensions") or []
        env["DEBFORGE_VSCODE_EXTENSIONS"] = "\n".join(exts)
        code = self._stream(["bash", str(script)], log_path, env=env)
        if code != 0:
            raise RuntimeError(f"postinstall {safe} exited {code}")

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--job-dir", required=True)
    args = parser.parse_args()
    job_dir = Path(args.job_dir)
    if not job_dir.is_dir():
        print(f"job dir missing: {job_dir}", file=sys.stderr)
        return 2
    # Small delay so the UI can attach before first status write races.
    time.sleep(0.15)
    return JobRunner(job_dir).run()


if __name__ == "__main__":
    raise SystemExit(main())
