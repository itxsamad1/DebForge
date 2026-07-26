#!/usr/bin/env bash
# Install nvm + Node LTS for the invoking (non-root) user when possible.
set -euo pipefail

TARGET_USER="${SUDO_USER:-${USER:-root}}"
TARGET_HOME="$(getent passwd "$TARGET_USER" | cut -d: -f6)"
if [[ -z "$TARGET_HOME" || ! -d "$TARGET_HOME" ]]; then
  TARGET_HOME="$HOME"
  TARGET_USER="$(id -un)"
fi

export NVM_DIR="${TARGET_HOME}/.nvm"
echo "Installing nvm into $NVM_DIR for user $TARGET_USER"

if [[ ! -d "$NVM_DIR" ]]; then
  # Pin a known nvm release tag.
  sudo -u "$TARGET_USER" bash -c 'curl -fsSL https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.1/install.sh | bash'
fi

sudo -u "$TARGET_USER" bash -lc '
  export NVM_DIR="$HOME/.nvm"
  # shellcheck disable=SC1091
  [ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh"
  nvm install --lts
  nvm alias default "lts/*"
  corepack enable || true
  node -v
  npm -v
'

# System-wide shim so new shells without nvm sourcing still find node (best-effort).
BIN_DIR="/usr/local/bin"
if [[ -x "$NVM_DIR/nvm.sh" ]] || [[ -f "$NVM_DIR/nvm.sh" ]]; then
  NODE_BIN="$(sudo -u "$TARGET_USER" bash -lc 'export NVM_DIR="$HOME/.nvm"; . "$NVM_DIR/nvm.sh"; command -v node')"
  if [[ -n "$NODE_BIN" && -x "$NODE_BIN" ]]; then
    ln -sfn "$NODE_BIN" "$BIN_DIR/node" || true
    NPM_BIN="$(dirname "$NODE_BIN")/npm"
    NPX_BIN="$(dirname "$NODE_BIN")/npx"
    [[ -x "$NPM_BIN" ]] && ln -sfn "$NPM_BIN" "$BIN_DIR/npm" || true
    [[ -x "$NPX_BIN" ]] && ln -sfn "$NPX_BIN" "$BIN_DIR/npx" || true
  fi
fi

echo "nvm + Node LTS ready"
