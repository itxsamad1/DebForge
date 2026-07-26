#!/usr/bin/env bash
# Official rustup (non-interactive)
set -euo pipefail

TARGET_USER="${SUDO_USER:-${USER:-root}}"
TARGET_HOME="$(getent passwd "$TARGET_USER" | cut -d: -f6)"
sudo -u "$TARGET_USER" bash -lc 'curl --proto "=https" --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y'
CARGO_BIN="${TARGET_HOME}/.cargo/bin"
if [[ -d "$CARGO_BIN" ]]; then
  for b in rustc cargo rustup; do
    [[ -x "$CARGO_BIN/$b" ]] && ln -sfn "$CARGO_BIN/$b" "/usr/local/bin/$b" || true
  done
fi
echo "rustup installed"
