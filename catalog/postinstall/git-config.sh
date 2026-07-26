#!/usr/bin/env bash
set -euo pipefail

NAME="${DEBFORGE_GIT_NAME:-}"
EMAIL="${DEBFORGE_GIT_EMAIL:-}"

# Prefer system config when root; otherwise user global. Never fail the install
# batch just because identity was already set or home is missing.
set_git() {
  local key="$1"
  local value="$2"
  if [[ -z "$value" ]]; then
    return 0
  fi
  if git config --system "$key" "$value" 2>/dev/null; then
    return 0
  fi
  git config --global "$key" "$value" 2>/dev/null || true
}

set_git user.name "$NAME"
set_git user.email "$EMAIL"
set_git init.defaultBranch main

echo "git defaults applied"
