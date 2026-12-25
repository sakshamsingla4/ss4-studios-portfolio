#!/usr/bin/env bash
# ========================================================
# SS4 Studios Custom OS - Native Linux ISO Generator
# Creates dist/SS4-Studios-Native-Linux-x86_64.iso
# ========================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
OUTPUT_DIR="${ROOT_DIR}/dist"
STAGE_DIR="/tmp/ss4_native_iso_stage"
OUTPUT_ISO="${OUTPUT_DIR}/SS4-Studios-Native-Linux-x86_64.iso"

echo "=== [1/4] Compiling Native C Binaries ==="
cd "${SCRIPT_DIR}"
make clean
make

echo "=== [2/4] Packaging Native Root Filesystem ==="
rm -rf "${STAGE_DIR}"
mkdir -p "${STAGE_DIR}/boot/grub"
mkdir -p "${STAGE_DIR}/live"
mkdir -p "${OUTPUT_DIR}"

SQUASH_ROOT="/tmp/ss4_native_squashfs"
rm -rf "${SQUASH_ROOT}"
mkdir -p "${SQUASH_ROOT}/usr/local/bin"
mkdir -p "${SQUASH_ROOT}/usr/share/xsessions"
mkdir -p "${SQUASH_ROOT}/etc"

# Install native C binaries
cp "${SCRIPT_DIR}/bin/ss4-wm" "${SQUASH_ROOT}/usr/local/bin/"
cp "${SCRIPT_DIR}/bin/ss4-panel" "${SQUASH_ROOT}/usr/local/bin/"
cp "${SCRIPT_DIR}/apps/ss4-term" "${SQUASH_ROOT}/usr/local/bin/"
cp "${SCRIPT_DIR}/apps/ss4-files" "${SQUASH_ROOT}/usr/local/bin/"
cp "${SCRIPT_DIR}/apps/ss4-monitor" "${SQUASH_ROOT}/usr/local/bin/"
cp "${SCRIPT_DIR}/session/ss4-session.sh" "${SQUASH_ROOT}/usr/local/bin/ss4-session"
chmod +x "${SQUASH_ROOT}/usr/local/bin/"*

# Desktop session entry
cat << 'EOF' > "${SQUASH_ROOT}/usr/share/xsessions/ss4-os.desktop"
[Desktop Entry]
Name=SS4 Studios OS
Comment=SS4 Studios Zero-Gravity Native Desktop
Exec=/usr/local/bin/ss4-session
Type=Application
EOF

# Issue banner
cat << 'EOF' > "${SQUASH_ROOT}/etc/issue"

  __ ____ ____  _  _     ____ _____ _   _ ____ ___ ___  ____ 
 / _/ ___/ ___|| || |   / ___|_   _| | | |  _ \_ _/ _ \/ ___|
 \__ \___ \___ \| || |_  \___ \ | | | | | | | | | | | | \___ \
  __) |__) |__) |__   _|  __) || | | |_| | |_| | | |_| |___) |
 |___/____/____/   |_|   |____/ |_|  \___/|____/___\___/|____/ 
                     NATIVE LINUX OPERATING SYSTEM

EOF

mksquashfs "${SQUASH_ROOT}" "${STAGE_DIR}/live/filesystem.squashfs" -comp xz -b 1048576 -noappend

echo "=== [3/4] Configuring Standalone GRUB Bootloader ==="
cat << 'EOF' > "${STAGE_DIR}/boot/grub/grub.cfg"
set default=0
set timeout=3

insmod efi_gop
insmod font

menuentry "SS4 Studios Operating System (Native Linux Edition)" {
    linux /live/vmlinuz boot=live quiet splash
    initrd /live/initrd.img
}

menuentry "SS4 Studios OS (Safe Graphics VESA Mode)" {
    linux /live/vmlinuz boot=live nomodeset quiet splash
    initrd /live/initrd.img
}
EOF

echo "=== [4/4] Generating Bootable Hybrid ISO with Xorriso ==="
xorriso -as mkisofs \
    -iso-level 3 \
    -full-iso9660-filenames \
    -volid "SS4_STUDIOS_LINUX" \
    -output "${OUTPUT_ISO}" \
    "${STAGE_DIR}"

echo "=========================================================="
echo " NATIVE LINUX OPERATING SYSTEM ISO GENERATED:"
echo " ${OUTPUT_ISO}"
echo "=========================================================="
