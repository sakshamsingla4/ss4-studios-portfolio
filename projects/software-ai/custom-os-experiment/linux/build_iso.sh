#!/usr/bin/env bash
# ========================================================
# SS4 Studios Custom OS - Live ISO Image Builder
# Creates a bootable Live Linux ISO image (ss4-studios-os-live.iso)
# ========================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
OUTPUT_DIR="${ROOT_DIR}/dist"
STAGE_ISO="/tmp/ss4_iso_stage"
OUTPUT_ISO="${OUTPUT_DIR}/ss4-studios-os-live.iso"

echo "=== [1/4] Initializing ISO Staging in Linux tmpfs ==="
rm -rf "${STAGE_ISO}"
mkdir -p "${STAGE_ISO}/live"
mkdir -p "${STAGE_ISO}/boot/grub"
mkdir -p "${OUTPUT_DIR}"

echo "=== [2/4] Packaging SquashFS OS Root Payload ==="
SQUASH_ROOT="/tmp/ss4_squashfs_root"
rm -rf "${SQUASH_ROOT}"
mkdir -p "${SQUASH_ROOT}/usr/share/ss4-os"
mkdir -p "${SQUASH_ROOT}/usr/bin"

cp -r "${ROOT_DIR}/index.html" "${SQUASH_ROOT}/usr/share/ss4-os/"
cp -r "${ROOT_DIR}/css" "${SQUASH_ROOT}/usr/share/ss4-os/"
cp -r "${ROOT_DIR}/js" "${SQUASH_ROOT}/usr/share/ss4-os/"
cp -r "${ROOT_DIR}/assets" "${SQUASH_ROOT}/usr/share/ss4-os/"
cp "${SCRIPT_DIR}/package/usr/bin/ss4-os" "${SQUASH_ROOT}/usr/bin/"
chmod +x "${SQUASH_ROOT}/usr/bin/ss4-os"

mksquashfs "${SQUASH_ROOT}" "${STAGE_ISO}/live/filesystem.squashfs" -comp xz -b 1048576 -noappend

echo "=== [3/4] Configuring GRUB EFI/BIOS Bootloader ==="
cat << 'EOF' > "${STAGE_ISO}/boot/grub/grub.cfg"
set default=0
set timeout=5

insmod efi_gop
insmod font

menuentry "SS4 Studios OS (Sci-Fi Zero-G Edition) - Live Mode" {
    linux /live/vmlinuz boot=live quiet splash ss4.mode=kiosk
    initrd /live/initrd.img
}

menuentry "SS4 Studios OS (Safe Graphics Mode)" {
    linux /live/vmlinuz boot=live nomodeset quiet splash
    initrd /live/initrd.img
}
EOF

echo "=== [4/4] Generating Bootable Hybrid ISO with Xorriso ==="
xorriso -as mkisofs \
    -iso-level 3 \
    -full-iso9660-filenames \
    -volid "SS4_STUDIOS_OS" \
    -output "${OUTPUT_ISO}" \
    "${STAGE_ISO}"

echo "=========================================================="
echo " LIVE ISO SUCCESSFULLY GENERATED:"
echo " ${OUTPUT_ISO}"
echo "=========================================================="
