#!/usr/bin/env bash
# Official Docker CE apt repository + engine + compose plugin.
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive

. /etc/os-release
CODENAME="${VERSION_CODENAME:-}"
ID_LOWER="${ID:-}"

# Map Kali/Parrot to a Debian/Ubuntu codename Docker supports when needed.
case "$ID_LOWER" in
  ubuntu) DOCKER_OS="ubuntu"; DOCKER_CODENAME="$CODENAME" ;;
  debian) DOCKER_OS="debian"; DOCKER_CODENAME="$CODENAME" ;;
  kali|parrot)
    DOCKER_OS="debian"
    DOCKER_CODENAME="bookworm"
    ;;
  *)
    DOCKER_OS="debian"
    DOCKER_CODENAME="bookworm"
    ;;
esac

apt-get update -y
apt-get install -y ca-certificates curl gnupg

install -m 0755 -d /etc/apt/keyrings
if [[ ! -f /etc/apt/keyrings/docker.asc ]]; then
  curl -fsSL "https://download.docker.com/linux/${DOCKER_OS}/gpg" -o /etc/apt/keyrings/docker.asc
  chmod a+r /etc/apt/keyrings/docker.asc
fi

echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/${DOCKER_OS} ${DOCKER_CODENAME} stable" \
  > /etc/apt/sources.list.d/docker.list

apt-get update -y
apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

systemctl enable --now docker || true
echo "Docker CE installed"
