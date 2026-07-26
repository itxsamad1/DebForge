#!/usr/bin/env bash
# DebForge launcher — double-click or run from a terminal on Ubuntu / Kali / Parrot.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

PORT=0
NO_BROWSER=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    -Port|--port) PORT="${2:-0}"; shift 2 ;;
    -NoBrowser|--no-browser) NO_BROWSER=1; shift ;;
    -h|--help)
      cat <<'EOF'
DebForge — one-click Debian-family setup

  ./DebForge.sh                 normal launch
  ./DebForge.sh --port 47120    use a specific port
  ./DebForge.sh --no-browser    start server without opening a browser
EOF
      exit 0
      ;;
    *) echo "Unknown option: $1" >&2; exit 1 ;;
  esac
done

if ! command -v python3 >/dev/null 2>&1; then
  echo "python3 is required. On Ubuntu: sudo apt-get install -y python3" >&2
  exit 1
fi

ARGS=(python3 "$ROOT/start.py")
if [[ "$PORT" != "0" ]]; then
  ARGS+=(--port "$PORT")
fi
if [[ "$NO_BROWSER" == "1" ]]; then
  ARGS+=(--no-browser)
fi

exec "${ARGS[@]}"
