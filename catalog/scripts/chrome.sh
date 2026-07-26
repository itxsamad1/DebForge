#!/usr/bin/env bash
# Google Chrome stable .deb
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
cd "$TMP"

apt-get update -y
apt-get install -y wget ca-certificates
wget -q https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb
apt-get install -y ./google-chrome-stable_current_amd64.deb
echo "Google Chrome installed"
