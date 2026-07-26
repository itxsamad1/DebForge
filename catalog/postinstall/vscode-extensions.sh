#!/usr/bin/env bash
set -euo pipefail

if ! command -v code >/dev/null; then
  echo "code not on PATH; skip extensions"
  exit 0
fi

TARGET_USER="${SUDO_USER:-${USER:-root}}"
EXTS="${DEBFORGE_VSCODE_EXTENSIONS:-}"
if [[ -z "$EXTS" ]]; then
  echo "No VS Code extensions requested"
  exit 0
fi

while IFS= read -r ext; do
  [[ -z "$ext" ]] && continue
  sudo -u "$TARGET_USER" code --install-extension "$ext" --force || true
done <<< "$EXTS"
echo "VS Code extensions processed"
