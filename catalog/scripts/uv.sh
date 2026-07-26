#!/usr/bin/env bash
# Astral uv installer (official)
set -euo pipefail

TARGET_USER="${SUDO_USER:-${USER:-root}}"
TARGET_HOME="$(getent passwd "$TARGET_USER" | cut -d: -f6)"
sudo -u "$TARGET_USER" bash -lc 'curl -LsSf https://astral.sh/uv/install.sh | sh'
# Link into /usr/local/bin when present
UV_BIN="${TARGET_HOME}/.local/bin/uv"
if [[ -x "$UV_BIN" ]]; then
  ln -sfn "$UV_BIN" /usr/local/bin/uv || true
fi
echo "uv installed"
