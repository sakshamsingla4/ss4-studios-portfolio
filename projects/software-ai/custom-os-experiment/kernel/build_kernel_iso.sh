#!/usr/bin/env bash
# ========================================================
# SS4 Studios Custom OS - Bare-Metal Kernel ISO Builder
# Builds dist/ss4-baremetal-kernel.iso
# ========================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
OUTPUT_DIR="${ROOT_DIR}/dist"
STAGE_ISO="/tmp/ss4_kernel_iso_stage"
OUTPUT_ISO="${OUTPUT_DIR}/ss4-baremetal-kernel.iso"

echo "=== [1/3] Preparing Kernel ISO Payload ==="
rm -rf "${STAGE_ISO}"
mkdir -p "${STAGE_ISO}/boot/grub"
mkdir -p "${OUTPUT_DIR}"

cp "${SCRIPT_DIR}/ss4_kernel.bin" "${STAGE_ISO}/boot/"

cat << 'EOF' > "${STAGE_ISO}/boot/grub/grub.cfg"
set default=0
set timeout=2

menuentry "SS4 Studios Custom OS - Bare-Metal Kernel (Zero-G Edition)" {
    multiboot /boot/ss4_kernel.bin
    boot
}
EOF

echo "=== [2/3] Generating Bootable Multiboot ISO with Xorriso ==="
xorriso -as mkisofs \
    -iso-level 3 \
    -full-iso9660-filenames \
    -volid "SS4_BAREMETAL_OS" \
    -output "${OUTPUT_ISO}" \
    "${STAGE_ISO}"

echo "=========================================================="
echo " BARE-METAL KERNEL ISO READY:"
echo " ${OUTPUT_ISO}"
echo "=========================================================="
