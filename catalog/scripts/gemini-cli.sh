#!/usr/bin/env bash
# Gemini CLI via npm
set -euo pipefail

TARGET_USER="${SUDO_USER:-${USER:-root}}"
sudo -u "$TARGET_USER" bash -lc '
  export NVM_DIR="$HOME/.nvm"
  [ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh"
  if ! command -v npm >/dev/null; then
    echo "npm not found — install nvm-node first" >&2
    exit 1
  fi
  npm install -g @google/gemini-cli
  command -v gemini || true
'
echo "Gemini CLI installed"
