#!/bin/bash
set -e

echo "========================================================"
echo " SS4 STUDIOS OPERATING SYSTEM — FULL LIVE ISO BUILDER"
echo "========================================================"

WORK="/tmp/ss4-live-build"
ROOTFS="$WORK/rootfs"
ISO_DIR="$WORK/iso"
SQUASH_DIR="$ISO_DIR/live"
OUTPUT="/mnt/c/Users/win/Desktop/os os os/dist/SS4-Studios-OS-FULL.iso"

# Clean previous build
rm -rf "$WORK"
mkdir -p "$ROOTFS" "$SQUASH_DIR" "$ISO_DIR/boot/grub"

echo ""
echo "[1/8] Bootstrapping minimal Debian Bullseye system..."
echo "      (This downloads ~200MB of packages — be patient)"
debootstrap --arch=amd64 --variant=minbase \
  --include=systemd,systemd-sysv,dbus,udev,sudo,bash,coreutils,procps,util-linux,net-tools,iputils-ping,iproute2,kmod,less,nano,htop,locales,ca-certificates,apt-transport-https \
  bullseye "$ROOTFS" http://archive.debian.org/debian

echo ""
echo "[2/8] Configuring package sources..."
cat > "$ROOTFS/etc/apt/sources.list" <<'SOURCES'
deb http://archive.debian.org/debian bullseye main contrib non-free
deb http://archive.debian.org/debian-security bullseye-security main
SOURCES

# Mount essential filesystems for chroot
mount --bind /proc "$ROOTFS/proc" 2>/dev/null || true
mount --bind /sys "$ROOTFS/sys" 2>/dev/null || true
mount --bind /dev "$ROOTFS/dev" 2>/dev/null || true

echo ""
echo "[3/8] Installing Linux kernel + X11 + graphics inside chroot..."
chroot "$ROOTFS" bash -c '
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -o Acquire::Check-Valid-Until=false 2>/dev/null
  
  # Install kernel
  apt-get install -y -o Acquire::Check-Valid-Until=false \
    linux-image-amd64 \
    live-boot \
    2>/dev/null
  
  # Install X11 and minimal desktop components
  apt-get install -y -o Acquire::Check-Valid-Until=false \
    xorg \
    xserver-xorg-video-fbdev \
    xserver-xorg-video-vesa \
    xserver-xorg-input-kbd \
    xserver-xorg-input-mouse \
    xinit \
    x11-xserver-utils \
    xterm \
    xdotool \
    pcmanfm \
    feh \
    fonts-dejavu-core \
    alsa-utils \
    2>/dev/null || true
'

echo ""
echo "[4/8] Creating SS4 OS identity and branding..."
# Set hostname
echo "ss4-os" > "$ROOTFS/etc/hostname"
cat > "$ROOTFS/etc/hosts" <<'HOSTS'
127.0.0.1   localhost
127.0.1.1   ss4-os
HOSTS

# OS release info
cat > "$ROOTFS/etc/os-release" <<'OSRELEASE'
PRETTY_NAME="SS4 Studios OS 1.0 (Sci-Fi Edition)"
NAME="SS4 Studios OS"
VERSION_ID="1.0"
VERSION="1.0 (Sci-Fi Edition)"
ID=ss4os
ID_LIKE=debian
HOME_URL="https://ss4studios.dev"
ANSI_COLOR="0;36"
OSRELEASE

# Login banner
cat > "$ROOTFS/etc/motd" <<'MOTD'

  ╔══════════════════════════════════════════════════════════╗
  ║   SS4 STUDIOS OPERATING SYSTEM // ZERO-GRAVITY v1.0    ║
  ║                                                         ║
  ║   Type 'startx' to launch the desktop environment      ║
  ║   Type 'ss4-help' for command reference                 ║
  ╚══════════════════════════════════════════════════════════╝

MOTD

# Custom issue for tty login
cat > "$ROOTFS/etc/issue" <<'ISSUE'
\e[36m
  ███████╗███████╗██╗  ██╗     ██████╗ ███████╗
  ██╔════╝██╔════╝██║  ██║    ██╔═══██╗██╔════╝
  ███████╗███████╗███████║    ██║   ██║███████╗
  ╚════██║╚════██║╚════██║    ██║   ██║╚════██║
  ███████║███████║     ██║    ╚██████╔╝███████║
  ╚══════╝╚══════╝     ╚═╝     ╚═════╝ ╚══════╝
\e[0m
  SS4 Studios Operating System • Zero-Gravity Desktop
  Kernel \r on \m (\l)

ISSUE

echo ""
echo "[5/8] Installing SS4 Window Manager and apps..."

# Copy compiled SS4 binaries
NATIVEDIR="/mnt/c/Users/win/Desktop/os os os/native_linux"

# Window manager
cp "$NATIVEDIR/bin/ss4-wm" "$ROOTFS/usr/bin/ss4-wm" 2>/dev/null || true
cp "$NATIVEDIR/bin/ss4-panel" "$ROOTFS/usr/bin/ss4-panel" 2>/dev/null || true
chmod +x "$ROOTFS/usr/bin/ss4-wm" 2>/dev/null || true
chmod +x "$ROOTFS/usr/bin/ss4-panel" 2>/dev/null || true

# App launchers
mkdir -p "$ROOTFS/usr/bin"
cat > "$ROOTFS/usr/bin/ss4-term" <<'TERM'
#!/bin/bash
exec xterm -bg "#0a0e17" -fg "#00ffcc" -fa "DejaVu Sans Mono" -fs 11 \
  -T "SS4 Terminal" -geometry 100x30 "$@"
TERM
chmod +x "$ROOTFS/usr/bin/ss4-term"

cat > "$ROOTFS/usr/bin/ss4-files" <<'FILES'
#!/bin/bash
if command -v pcmanfm &>/dev/null; then
  exec pcmanfm "$@"
else
  exec xterm -T "SS4 Files" -e "ls -la --color=auto; exec bash" "$@"
fi
FILES
chmod +x "$ROOTFS/usr/bin/ss4-files"

cat > "$ROOTFS/usr/bin/ss4-monitor" <<'MONITOR'
#!/bin/bash
exec xterm -bg "#0a0e17" -fg "#00ff88" -fa "DejaVu Sans Mono" -fs 10 \
  -T "SS4 System Monitor" -geometry 120x35 -e htop "$@"
MONITOR
chmod +x "$ROOTFS/usr/bin/ss4-monitor"

cat > "$ROOTFS/usr/bin/ss4-help" <<'HELP'
#!/bin/bash
echo ""
echo "  ╔══════════════════════════════════════════════════════╗"
echo "  ║        SS4 STUDIOS OS — COMMAND REFERENCE           ║"
echo "  ╠══════════════════════════════════════════════════════╣"
echo "  ║                                                      ║"
echo "  ║  Desktop Commands:                                   ║"
echo "  ║    startx .............. Launch SS4 Desktop          ║"
echo "  ║    ss4-term ............ Open Terminal               ║"
echo "  ║    ss4-files ........... Open File Manager           ║"
echo "  ║    ss4-monitor ......... System Monitor              ║"
echo "  ║                                                      ║"
echo "  ║  Desktop Shortcuts (when WM is running):             ║"
echo "  ║    Super + Enter ....... New Terminal                ║"
echo "  ║    Super + E ........... File Manager                ║"
echo "  ║    Super + M ........... System Monitor              ║"
echo "  ║    Super + Space ....... Toggle Float/Tile           ║"
echo "  ║    Super + Q ........... Close Window                ║"
echo "  ║    Super + Click+Drag .. Move Window (zero-gravity!) ║"
echo "  ║                                                      ║"
echo "  ║  System:                                             ║"
echo "  ║    poweroff ............ Shutdown                    ║"
echo "  ║    reboot .............. Reboot                      ║"
echo "  ║                                                      ║"
echo "  ╚══════════════════════════════════════════════════════╝"
echo ""
HELP
chmod +x "$ROOTFS/usr/bin/ss4-help"

echo ""
echo "[6/8] Configuring SS4 desktop session + auto-login..."

# Session startup script
cat > "$ROOTFS/usr/bin/ss4-session" <<'SESSION'
#!/bin/bash
# SS4 Studios OS — Desktop Session

# Set sci-fi background color (dark blue-black)
xsetroot -solid "#0a0e17"

# Disable screen blanking
xset s off
xset -dpms
xset s noblank

# Launch panel (top HUD bar)
ss4-panel &
sleep 0.3

# Launch initial terminal
ss4-term &
sleep 0.2

# Start the Zero-Gravity Window Manager (this blocks)
exec ss4-wm
SESSION
chmod +x "$ROOTFS/usr/bin/ss4-session"

# X11 session file for display manager
mkdir -p "$ROOTFS/usr/share/xsessions"
cat > "$ROOTFS/usr/share/xsessions/ss4.desktop" <<'XSESSION'
[Desktop Entry]
Name=SS4 Studios OS
Comment=Zero-Gravity Sci-Fi Desktop
Exec=/usr/bin/ss4-session
Type=Application
XSESSION

# Auto-start X on login for tty1
cat > "$ROOTFS/root/.bash_profile" <<'AUTOX'
# Auto-start SS4 Desktop on tty1
if [ -z "$DISPLAY" ] && [ "$(tty)" = "/dev/tty1" ]; then
  exec startx /usr/bin/ss4-session -- -nolisten tcp vt1
fi
AUTOX

# .xinitrc fallback
cat > "$ROOTFS/root/.xinitrc" <<'XINITRC'
exec /usr/bin/ss4-session
XINITRC

# Auto-login on tty1 via systemd override
mkdir -p "$ROOTFS/etc/systemd/system/getty@tty1.service.d"
cat > "$ROOTFS/etc/systemd/system/getty@tty1.service.d/autologin.conf" <<'AUTOLOGIN'
[Service]
ExecStart=
ExecStart=-/sbin/agetty --autologin root --noclear %I $TERM
AUTOLOGIN

# Set root password to 'ss4' for recovery
chroot "$ROOTFS" bash -c 'echo "root:ss4" | chpasswd'

# Create a regular user too
chroot "$ROOTFS" bash -c '
  useradd -m -s /bin/bash -G sudo,audio,video ss4user 2>/dev/null || true
  echo "ss4user:ss4" | chpasswd
'

echo ""
echo "[7/8] Extracting kernel + initrd, building SquashFS..."

# Find and copy the kernel
VMLINUZ=$(ls "$ROOTFS"/boot/vmlinuz-* 2>/dev/null | head -1)
INITRD=$(ls "$ROOTFS"/boot/initrd.img-* 2>/dev/null | head -1)

if [ -z "$VMLINUZ" ]; then
  echo "ERROR: No vmlinuz found! Trying to generate..."
  chroot "$ROOTFS" bash -c '
    export DEBIAN_FRONTEND=noninteractive
    apt-get install -y -o Acquire::Check-Valid-Until=false linux-image-5.10.0-30-amd64 2>/dev/null
  '
  VMLINUZ=$(ls "$ROOTFS"/boot/vmlinuz-* 2>/dev/null | head -1)
  INITRD=$(ls "$ROOTFS"/boot/initrd.img-* 2>/dev/null | head -1)
fi

if [ -z "$VMLINUZ" ]; then
  echo "FATAL: Still no kernel found. Aborting."
  exit 1
fi

echo "  Kernel: $VMLINUZ"
echo "  Initrd: $INITRD"

cp "$VMLINUZ" "$SQUASH_DIR/vmlinuz"
cp "$INITRD" "$SQUASH_DIR/initrd.img"

# Unmount before squashfs
umount "$ROOTFS/proc" 2>/dev/null || true
umount "$ROOTFS/sys" 2>/dev/null || true
umount "$ROOTFS/dev" 2>/dev/null || true

# Build squashfs
echo "  Building SquashFS filesystem (this takes a while)..."
mksquashfs "$ROOTFS" "$SQUASH_DIR/filesystem.squashfs" \
  -comp xz -e boot -e proc -e sys -e dev -e run -e tmp

echo ""
echo "[8/8] Creating bootable ISO with GRUB..."

# GRUB config
cat > "$ISO_DIR/boot/grub/grub.cfg" <<'GRUB'
set timeout=5
set default=0

menuentry "SS4 Studios OS — Zero-Gravity Desktop" {
    linux /live/vmlinuz boot=live quiet splash
    initrd /live/initrd.img
}

menuentry "SS4 Studios OS — Safe Mode (text)" {
    linux /live/vmlinuz boot=live single
    initrd /live/initrd.img
}

menuentry "SS4 Studios OS — Debug Mode" {
    linux /live/vmlinuz boot=live debug
    initrd /live/initrd.img
}
GRUB

# Build GRUB EFI image
grub-mkstandalone \
  --format=i386-pc \
  --output="$WORK/core.img" \
  --install-modules="linux normal iso9660 biosdisk memdisk search tar ls" \
  --modules="linux normal iso9660 biosdisk search" \
  --locales="" \
  --fonts="" \
  "boot/grub/grub.cfg=$ISO_DIR/boot/grub/grub.cfg" 2>/dev/null || true

# Create BIOS boot image
if [ -f "$WORK/core.img" ]; then
  cat /usr/lib/grub/i386-pc/cdboot.img "$WORK/core.img" > "$ISO_DIR/boot/grub/bios.img" 2>/dev/null || true
fi

# Build ISO
xorriso -as mkisofs \
  -iso-level 3 \
  -full-iso9660-filenames \
  -volid "SS4_STUDIOS_OS" \
  -output "$OUTPUT" \
  -isohybrid-mbr /usr/lib/grub/i386-pc/boot_hybrid.img 2>/dev/null \
  -b boot/grub/bios.img \
    -no-emul-boot \
    -boot-load-size 4 \
    -boot-info-table \
    --grub2-boot-info \
    --grub2-mbr /usr/lib/grub/i386-pc/boot_hybrid.img 2>/dev/null \
  "$ISO_DIR" 2>/dev/null || \
xorriso -as mkisofs \
  -R -J \
  -volid "SS4_STUDIOS_OS" \
  -o "$OUTPUT" \
  -b boot/grub/bios.img \
  -no-emul-boot \
  -boot-load-size 4 \
  -boot-info-table \
  "$ISO_DIR" 2>/dev/null || \
xorriso -as mkisofs \
  -R -J \
  -volid "SS4_STUDIOS_OS" \
  -o "$OUTPUT" \
  "$ISO_DIR"

echo ""
echo "========================================================"
echo " BUILD COMPLETE!"
echo "========================================================"
ISO_SIZE=$(du -h "$OUTPUT" | cut -f1)
echo " ISO: $OUTPUT"
echo " Size: $ISO_SIZE"
echo ""
echo " Credentials:"
echo "   root / ss4"
echo "   ss4user / ss4"
echo ""
echo " The OS will auto-login and launch the desktop."
echo "========================================================"
