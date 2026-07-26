#!/usr/bin/env bash
set -euo pipefail

# Soft hint file for Android SDK paths (Flatpak Android Studio keeps SDK in user home).
TARGET_USER="${SUDO_USER:-${USER:-root}}"
TARGET_HOME="$(getent passwd "$TARGET_USER" | cut -d: -f6)"
SDK="${TARGET_HOME}/Android/Sdk"

cat > /etc/profile.d/debforge-android.sh <<EOF
# DebForge — Android SDK paths (created if you use Android Studio)
export ANDROID_HOME="\${ANDROID_HOME:-$SDK}"
export ANDROID_SDK_ROOT="\${ANDROID_SDK_ROOT:-\$ANDROID_HOME}"
export PATH="\$PATH:\$ANDROID_HOME/platform-tools:\$ANDROID_HOME/emulator:\$ANDROID_HOME/cmdline-tools/latest/bin"
EOF
chmod 644 /etc/profile.d/debforge-android.sh
echo "Android env profile written (SDK at $SDK when Studio creates it)"
