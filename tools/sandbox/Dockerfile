# Disposable Ubuntu container for DebForge install tests.
# Run this ON a Linux host or Linux VM — not on your daily Windows desktop,
# and not targeting WSL as the machine you care about.
#
# Usage (from repo root, on Linux):
#   docker build -t debforge-sandbox -f tools/sandbox/Dockerfile .
#   docker run --rm -it --privileged debforge-sandbox
#
# The container is throwaway. Closing it discards everything.

FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive
ENV TZ=UTC

RUN apt-get update -y \
 && apt-get install -y --no-install-recommends \
      python3 \
      ca-certificates \
      curl \
      sudo \
      passwd \
      locales \
 && rm -rf /var/lib/apt/lists/* \
 && useradd -m -s /bin/bash forge \
 && echo "forge ALL=(ALL) NOPASSWD:ALL" > /etc/sudoers.d/forge \
 && chmod 440 /etc/sudoers.d/forge

WORKDIR /opt/DebForge
COPY . /opt/DebForge
RUN chown -R forge:forge /opt/DebForge \
 && chmod +x /opt/DebForge/DebForge.sh \
 && find /opt/DebForge/catalog -name '*.sh' -exec chmod +x {} \; \
 && find /opt/DebForge/tools -name '*.py' -exec chmod +x {} \;

USER forge
WORKDIR /opt/DebForge

# Default: catalog + API smoke only (safe). Override CMD for full install drills.
CMD ["python3", "tools/smoke_test.py"]
