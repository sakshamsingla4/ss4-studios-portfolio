#!/bin/bash
set -e

ROOTFS="/tmp/ss4-live-build/rootfs"
ISO_DIR="/tmp/ss4-live-build/iso"
SQUASH_DIR="$ISO_DIR/live"
OUTPUT="/mnt/c/Users/win/Desktop/os os os/dist/SS4-Studios-OS-FULL.iso"

mount --bind /proc "$ROOTFS/proc" 2>/dev/null || true
mount --bind /sys "$ROOTFS/sys" 2>/dev/null || true
mount --bind /dev "$ROOTFS/dev" 2>/dev/null || true

echo "=== STEP 1: Generate initramfs ==="
chroot "$ROOTFS" update-initramfs -c -k 5.10.0-46-amd64 -b /boot 2>&1 | tail -5

echo "=== STEP 2: Check kernel files ==="
ls -lh "$ROOTFS/boot/vmlinuz-"* "$ROOTFS/boot/initrd.img-"* 2>/dev/null

echo "=== STEP 3: Branding ==="
echo "ss4-os" > "$ROOTFS/etc/hostname"
echo 'PRETTY_NAME="SS4 Studios OS 1.0"' > "$ROOTFS/etc/os-release"
echo 'NAME="SS4 Studios OS"' >> "$ROOTFS/etc/os-release"
echo 'VERSION_ID="1.0"' >> "$ROOTFS/etc/os-release"
echo 'ID=ss4os' >> "$ROOTFS/etc/os-release"

printf '\n  SS4 STUDIOS OS // ZERO-GRAVITY v1.0\n  Type ss4-help for commands\n\n' > "$ROOTFS/etc/motd"

echo "=== STEP 4: Install SS4 apps ==="
cat > "$ROOTFS/usr/bin/ss4-help" << 'HELPEOF'
#!/bin/bash
echo ""
echo "  SS4 STUDIOS OS - COMMAND REFERENCE"
echo "  ==================================="
echo "  ss4-help .......... This help"
echo "  ss4-sysinfo ....... System information"
echo "  htop .............. System monitor"
echo "  nano .............. Text editor"
echo "  poweroff .......... Shutdown"
echo "  reboot ............ Reboot"
echo ""
HELPEOF
chmod +x "$ROOTFS/usr/bin/ss4-help"

cat > "$ROOTFS/usr/bin/ss4-sysinfo" << 'SYSINFOEOF'
#!/bin/bash
echo ""
echo "  SS4 STUDIOS OS - SYSTEM INFO"
echo "  ============================="
U=$(uname -r)
A=$(uname -m)
M=$(free -h 2>/dev/null | awk '/Mem:/{print $3"/"$2}')
C=$(nproc 2>/dev/null)
echo "  Kernel: $U"
echo "  Arch:   $A"
echo "  Memory: $M"
echo "  CPUs:   $C"
echo ""
SYSINFOEOF
chmod +x "$ROOTFS/usr/bin/ss4-sysinfo"

# Auto-login
mkdir -p "$ROOTFS/etc/systemd/system/getty@tty1.service.d"
printf '[Service]\nExecStart=\nExecStart=-/sbin/agetty --autologin root --noclear %%I $TERM\n' \
  > "$ROOTFS/etc/systemd/system/getty@tty1.service.d/autologin.conf"

chroot "$ROOTFS" bash -c 'echo "root:ss4" | chpasswd' 2>/dev/null || true

echo 'ss4-sysinfo' >> "$ROOTFS/root/.bashrc"
echo 'ss4-help' >> "$ROOTFS/root/.bashrc"
echo 'export PS1="\[\e[36m\]ss4-os\[\e[0m\]:\[\e[32m\]\w\[\e[0m\]# "' >> "$ROOTFS/root/.bashrc"

echo "=== STEP 5: Copy kernel to ISO ==="
mkdir -p "$SQUASH_DIR"
cp "$ROOTFS/boot/vmlinuz-5.10.0-46-amd64" "$SQUASH_DIR/vmlinuz"
cp "$ROOTFS/boot/initrd.img-5.10.0-46-amd64" "$SQUASH_DIR/initrd.img" 2>/dev/null || true
ls -lh "$SQUASH_DIR/"

echo "=== STEP 6: Build SquashFS ==="
umount "$ROOTFS/proc" 2>/dev/null || true
umount "$ROOTFS/sys" 2>/dev/null || true
umount "$ROOTFS/dev" 2>/dev/null || true
rm -f "$SQUASH_DIR/filesystem.squashfs"
mksquashfs "$ROOTFS" "$SQUASH_DIR/filesystem.squashfs" -comp gzip -e boot -e proc -e sys -e dev -e run -e tmp

echo "=== STEP 7: GRUB config ==="
mkdir -p "$ISO_DIR/boot/grub"
cat > "$ISO_DIR/boot/grub/grub.cfg" << 'GRUBEOF'
set timeout=5
set default=0
menuentry "SS4 Studios OS - Boot" {
    linux /live/vmlinuz boot=live quiet
    initrd /live/initrd.img
}
menuentry "SS4 Studios OS - Safe Mode" {
    linux /live/vmlinuz boot=live single
    initrd /live/initrd.img
}
GRUBEOF

echo "=== STEP 8: Build ISO ==="
grub-mkstandalone --format=i386-pc \
  --output="$ISO_DIR/boot/grub/core.img" \
  --install-modules="linux normal iso9660 biosdisk memdisk search tar ls" \
  --modules="linux normal iso9660 biosdisk search" \
  --locales="" --fonts="" \
  "boot/grub/grub.cfg=$ISO_DIR/boot/grub/grub.cfg" 2>/dev/null

cat /usr/lib/grub/i386-pc/cdboot.img "$ISO_DIR/boot/grub/core.img" > "$ISO_DIR/boot/grub/bios.img"

xorriso -as mkisofs -R -J \
  -volid "SS4_STUDIOS_OS" \
  -o "$OUTPUT" \
  -b boot/grub/bios.img \
  -no-emul-boot -boot-load-size 4 -boot-info-table \
  "$ISO_DIR"

echo ""
echo "========================================"
echo " BUILD COMPLETE!"
echo "========================================"
ls -lh "$OUTPUT"
echo " Login: root / ss4"
echo "========================================"
