#!/usr/bin/env bash
# Claude Code via npm (needs node from nvm-node)
set -euo pipefail

TARGET_USER="${SUDO_USER:-${USER:-root}}"
sudo -u "$TARGET_USER" bash -lc '
  export NVM_DIR="$HOME/.nvm"
  [ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh"
  if ! command -v npm >/dev/null; then
    echo "npm not found — install nvm-node first" >&2
    exit 1
  fi
  npm install -g @anthropic-ai/claude-code
  command -v claude
'
echo "Claude Code installed"
