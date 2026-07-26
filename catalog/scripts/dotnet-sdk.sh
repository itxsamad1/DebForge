#!/usr/bin/env bash
# Microsoft .NET SDK via packages.microsoft.com
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive

. /etc/os-release
apt-get update -y
apt-get install -y wget apt-transport-https

# Prefer Ubuntu package feed when on Ubuntu; otherwise Debian.
if [[ "${ID:-}" == "ubuntu" ]]; then
  wget https://packages.microsoft.com/config/ubuntu/${VERSION_ID}/packages-microsoft-prod.deb -O /tmp/packages-microsoft-prod.deb
else
  wget https://packages.microsoft.com/config/debian/12/packages-microsoft-prod.deb -O /tmp/packages-microsoft-prod.deb
fi
dpkg -i /tmp/packages-microsoft-prod.deb
apt-get update -y
apt-get install -y dotnet-sdk-8.0
echo ".NET SDK installed"
