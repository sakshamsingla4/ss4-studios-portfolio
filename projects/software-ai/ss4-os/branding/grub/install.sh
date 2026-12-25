#!/bin/sh
set -e
THEME_DIR="/boot/grub/themes/ss4-os"
mkdir -p "$THEME_DIR"
cp -r "$(dirname "$0")"/* "$THEME_DIR/"
if [ -f /etc/default/grub ]; then
    sed -i '/GRUB_THEME=/d' /etc/default/grub
    echo "GRUB_THEME=\"$THEME_DIR/theme.txt\"" >> /etc/default/grub
    which update-grub >/dev/null 2>&1 && update-grub || true
fi
