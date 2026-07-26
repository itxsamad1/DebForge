#!/usr/bin/env bash
set -euo pipefail

# Point JAVA_HOME at the default javac home when available.
JAVA_HOME_PATH="$(dirname "$(dirname "$(readlink -f "$(command -v javac)" 2>/dev/null || true)")" 2>/dev/null || true)"
if [[ -z "$JAVA_HOME_PATH" || ! -d "$JAVA_HOME_PATH" ]]; then
  for cand in /usr/lib/jvm/java-21-openjdk-* /usr/lib/jvm/java-17-openjdk-*; do
    if [[ -d "$cand" ]]; then
      JAVA_HOME_PATH="$cand"
      break
    fi
  done
fi

if [[ -n "${JAVA_HOME_PATH:-}" && -d "$JAVA_HOME_PATH" ]]; then
  echo "export JAVA_HOME=\"$JAVA_HOME_PATH\"" > /etc/profile.d/debforge-java.sh
  echo "export PATH=\"\$JAVA_HOME/bin:\$PATH\"" >> /etc/profile.d/debforge-java.sh
  chmod 644 /etc/profile.d/debforge-java.sh
  echo "JAVA_HOME -> $JAVA_HOME_PATH"
fi
