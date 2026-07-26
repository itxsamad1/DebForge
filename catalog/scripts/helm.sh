#!/usr/bin/env bash
# Helm via official install script (pinned to get.helm.sh)
set -euo pipefail
curl -fsSL https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | bash
echo "Helm installed"
