#!/bin/bash
set -e
ROOTFS="/tmp/ss4-live-build/rootfs"
ISO_DIR="/tmp/ss4-live-build/iso"
SQUASH_DIR="$ISO_DIR/live"
OUTPUT="/mnt/c/Users/win/Desktop/os os os/dist/SS4-Studios-OS-FULL.iso"

echo "=== Using existing kernel + initrd ==="
ls -lh "$ROOTFS/boot/vmlinuz-5.10.0-46-amd64" "$ROOTFS/boot/initrd.img-5.10.0-46-amd64"

echo "=== Branding ==="
echo "ss4-os" > "$ROOTFS/etc/hostname"
printf 'PRETTY_NAME="SS4 Studios OS 1.0"\nNAME="SS4 Studios OS"\nVERSION_ID="1.0"\nID=ss4os\n' > "$ROOTFS/etc/os-release"
printf '\n  SS4 STUDIOS OS // ZERO-GRAVITY v1.0\n  Type ss4-help for commands\n\n' > "$ROOTFS/etc/motd"

echo "=== SS4 apps ==="
printf '#!/bin/bash\necho ""\necho "  SS4 STUDIOS OS - COMMANDS"\necho "  ss4-sysinfo .. System info"\necho "  htop ......... Monitor"\necho "  nano ......... Editor"\necho "  poweroff ..... Shutdown"\necho "  reboot ....... Reboot"\necho ""\n' > "$ROOTFS/usr/bin/ss4-help"
chmod +x "$ROOTFS/usr/bin/ss4-help"

printf '#!/bin/bash\necho ""\necho "  SS4 STUDIOS OS"\necho "  Kernel: $(uname -r)"\necho "  Arch:   $(uname -m)"\necho "  CPUs:   $(nproc)"\necho ""\n' > "$ROOTFS/usr/bin/ss4-sysinfo"
chmod +x "$ROOTFS/usr/bin/ss4-sysinfo"

mkdir -p "$ROOTFS/etc/systemd/system/getty@tty1.service.d"
printf '[Service]\nExecStart=\nExecStart=-/sbin/agetty --autologin root --noclear %%I $TERM\n' > "$ROOTFS/etc/systemd/system/getty@tty1.service.d/autologin.conf"
echo 'export PS1="\[\e[36m\]ss4-os\[\e[0m\]:\[\e[32m\]\w\[\e[0m\]# "' >> "$ROOTFS/root/.bashrc"

echo "=== Copy kernel to ISO ==="
mkdir -p "$SQUASH_DIR"
cp "$ROOTFS/boot/vmlinuz-5.10.0-46-amd64" "$SQUASH_DIR/vmlinuz"
cp "$ROOTFS/boot/initrd.img-5.10.0-46-amd64" "$SQUASH_DIR/initrd.img"

echo "=== SquashFS (gzip for speed) ==="
umount "$ROOTFS/proc" 2>/dev/null || true
umount "$ROOTFS/sys" 2>/dev/null || true
umount "$ROOTFS/dev" 2>/dev/null || true
rm -f "$SQUASH_DIR/filesystem.squashfs"
mksquashfs "$ROOTFS" "$SQUASH_DIR/filesystem.squashfs" -comp gzip -e boot -e proc -e sys -e dev -e run -e tmp

echo "=== GRUB ==="
mkdir -p "$ISO_DIR/boot/grub"
printf 'set timeout=5\nset default=0\nmenuentry "SS4 Studios OS - Boot" {\n    linux /live/vmlinuz boot=live quiet\n    initrd /live/initrd.img\n}\nmenuentry "SS4 Studios OS - Safe Mode" {\n    linux /live/vmlinuz boot=live single\n    initrd /live/initrd.img\n}\n' > "$ISO_DIR/boot/grub/grub.cfg"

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
echo "======== DONE ========"
ls -lh "$OUTPUT"
echo "Login: root / ss4"
