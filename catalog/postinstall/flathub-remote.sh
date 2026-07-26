#!/usr/bin/env bash
set -euo pipefail

if ! command -v flatpak >/dev/null; then
  echo "flatpak missing" >&2
  exit 1
fi
flatpak remote-add --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
echo "Flathub remote ensured"
