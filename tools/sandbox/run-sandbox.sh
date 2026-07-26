#!/usr/bin/env bash
# Build and run DebForge smoke tests inside a disposable Ubuntu 24.04 container.
# Intended for a Linux host / Linux VM. Do not use this to modify your daily machine.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
IMAGE="debforge-sandbox:local"

if ! command -v docker >/dev/null 2>&1; then
  echo "docker is required on the Linux host that runs this sandbox." >&2
  exit 1
fi

echo "Building $IMAGE …"
docker build -t "$IMAGE" -f "$ROOT/tools/sandbox/Dockerfile" "$ROOT"

echo "Running smoke test in disposable container …"
docker run --rm "$IMAGE"

echo "Optional interactive shell:"
echo "  docker run --rm -it $IMAGE bash"
echo "Then: ./DebForge.sh --no-browser"
