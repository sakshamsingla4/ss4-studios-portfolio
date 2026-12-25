#!/usr/bin/env bash
# ========================================================
# SS4 Studios Custom OS - Universal Linux Installer
# Installs SS4 Studios OS on Debian, Ubuntu, Mint, Arch, etc.
# ========================================================

set -e

if [ "$EUID" -ne 0 ]; then
  echo "[ERROR] Please run this installer as root (e.g. sudo bash install_linux.sh)"
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

echo "=========================================================="
echo " Installing SS4 Studios Custom OS (Sci-Fi Edition)..."
echo " Target: /usr/share/ss4-os"
echo " Binary: /usr/bin/ss4-os"
echo "=========================================================="

mkdir -p /usr/share/ss4-os
cp -r "${ROOT_DIR}/index.html" /usr/share/ss4-os/
cp -r "${ROOT_DIR}/css" /usr/share/ss4-os/
cp -r "${ROOT_DIR}/js" /usr/share/ss4-os/
cp -r "${ROOT_DIR}/assets" /usr/share/ss4-os/

mkdir -p /usr/bin
cp "${SCRIPT_DIR}/package/usr/bin/ss4-os" /usr/bin/ss4-os
chmod +x /usr/bin/ss4-os

mkdir -p /usr/share/xsessions /usr/share/wayland-sessions /usr/share/applications
cp "${SCRIPT_DIR}/package/usr/share/xsessions/ss4-os.desktop" /usr/share/xsessions/
cp "${SCRIPT_DIR}/package/usr/share/wayland-sessions/ss4-os.desktop" /usr/share/wayland-sessions/
cp "${SCRIPT_DIR}/package/usr/share/applications/ss4-os.desktop" /usr/share/applications/

mkdir -p /etc/systemd/system
cp "${SCRIPT_DIR}/package/etc/systemd/system/ss4-os.service" /etc/systemd/system/

echo "=========================================================="
echo " SS4 Studios Custom OS has been successfully installed!"
echo " • To launch now: run 'ss4-os'"
echo " • To use as desktop session: Log out and choose 'SS4 Studios OS'"
echo " • To enable dedicated appliance mode: systemctl enable --now ss4-os.service"
echo "=========================================================="
