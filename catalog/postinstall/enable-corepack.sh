#!/usr/bin/env bash
set -euo pipefail

TARGET_USER="${SUDO_USER:-${USER:-root}}"
sudo -u "$TARGET_USER" bash -lc '
  export NVM_DIR="$HOME/.nvm"
  [ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh"
  if command -v corepack >/dev/null; then
    corepack enable
    echo "corepack enabled"
  else
    echo "corepack not found (ok if Node is very old)"
  fi
'
