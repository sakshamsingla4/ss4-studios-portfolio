#!/usr/bin/env bash
# ========================================================
# SS4 Studios Custom OS - Debian Package Builder
# Builds ss4-studios-os_1.0.0_amd64.deb
# ========================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
OUTPUT_DIR="${ROOT_DIR}/dist"
STAGE_DIR="/tmp/ss4_pkg_build"

echo "=== [1/4] Preparing package payload in native Linux filesystem ==="
rm -rf "${STAGE_DIR}"
mkdir -p "${STAGE_DIR}"
mkdir -p "${OUTPUT_DIR}"

# Copy package structure to /tmp where POSIX permissions are strictly supported
cp -r "${SCRIPT_DIR}/package/"* "${STAGE_DIR}/"
mkdir -p "${STAGE_DIR}/usr/share/ss4-os"

# Copy Web OS sources
cp -r "${ROOT_DIR}/index.html" "${STAGE_DIR}/usr/share/ss4-os/"
cp -r "${ROOT_DIR}/css" "${STAGE_DIR}/usr/share/ss4-os/"
cp -r "${ROOT_DIR}/js" "${STAGE_DIR}/usr/share/ss4-os/"
cp -r "${ROOT_DIR}/assets" "${STAGE_DIR}/usr/share/ss4-os/"

echo "=== [2/4] Setting Linux permissions ==="
chmod 755 "${STAGE_DIR}"
chmod 755 "${STAGE_DIR}/DEBIAN"
chmod 755 "${STAGE_DIR}/DEBIAN/postinst"
chmod 644 "${STAGE_DIR}/DEBIAN/control"
chmod 755 "${STAGE_DIR}/usr"
chmod 755 "${STAGE_DIR}/usr/bin"
chmod 755 "${STAGE_DIR}/usr/bin/ss4-os"
chmod 755 "${STAGE_DIR}/usr/share"
chmod 755 "${STAGE_DIR}/usr/share/applications"
chmod 755 "${STAGE_DIR}/usr/share/xsessions"
chmod 755 "${STAGE_DIR}/usr/share/wayland-sessions"
chmod 755 "${STAGE_DIR}/usr/share/ss4-os"
find "${STAGE_DIR}/usr/share/ss4-os" -type d -exec chmod 755 {} +
find "${STAGE_DIR}/usr/share/ss4-os" -type f -exec chmod 644 {} +

echo "=== [3/4] Building Debian package (.deb) ==="
dpkg-deb --build --root-owner-group "${STAGE_DIR}" "${OUTPUT_DIR}/ss4-studios-os_1.0.0_amd64.deb"

echo "=== [4/4] Package Verification ==="
dpkg-deb --info "${OUTPUT_DIR}/ss4-studios-os_1.0.0_amd64.deb"

echo "=========================================================="
echo " SUCCESS: Package built at:"
echo " ${OUTPUT_DIR}/ss4-studios-os_1.0.0_amd64.deb"
echo "=========================================================="
