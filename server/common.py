"""Shared helpers — JSON I/O, paths, sanitization."""

from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def read_json(path: Path, default: Any = None) -> Any:
    try:
        with path.open("r", encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        return default
    except (json.JSONDecodeError, OSError):
        return default


def write_json(path: Path, value: Any) -> None:
    ensure_dir(path.parent)
    data = json.dumps(value, indent=2, ensure_ascii=False) + "\n"
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp-", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(data)
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def append_log(path: Path, line: str) -> None:
    ensure_dir(path.parent)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(line.rstrip("\n") + "\n")


def sanitize_options(raw: Any) -> dict:
    raw = raw if isinstance(raw, dict) else {}
    git_name = str(raw.get("gitName") or "")[:100]
    git_email = str(raw.get("gitEmail") or "")[:200]
    git_name = re.sub(r'[`"$;&|<>\r\n]', "", git_name).strip()
    if git_email and not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", git_email):
        git_email = ""

    vscode: list[str] = []
    for ext in raw.get("vscodeExtensions") or []:
        if isinstance(ext, str) and re.match(
            r"^[A-Za-z0-9][A-Za-z0-9\-]*\.[A-Za-z0-9][A-Za-z0-9\-\.]*$", ext
        ):
            vscode.append(ext)
            if len(vscode) >= 50:
                break

    return {
        "gitName": git_name,
        "gitEmail": git_email,
        "vscodeExtensions": vscode,
    }
