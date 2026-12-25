#!/usr/bin/env bash
set -e

ISO_PATH="${1:-}"
ARCH="${2:-amd64}"
TIMEOUT_SEC="${3:-120}"

if [ -z "$ISO_PATH" ] || [ ! -f "$ISO_PATH" ]; then
    echo "[!] ERROR: ISO not found: '$ISO_PATH'"
    exit 1
fi

echo "========================================================"
echo " SS4 OS Headless Boot Verification"
echo " ISO: $ISO_PATH"
echo " Arch: $ARCH | Timeout: ${TIMEOUT_SEC}s"
echo "========================================================"

LOG_FILE="/tmp/ss4-boot-test-${ARCH}.log"
rm -f "$LOG_FILE"

if [ "$ARCH" = "i386" ]; then
    QEMU_BIN="qemu-system-i386"
    QEMU_FLAGS="-m 2048 -smp 1 -cdrom $ISO_PATH -boot d -nographic -serial file:$LOG_FILE"
else
    QEMU_BIN="qemu-system-x86_64"
    KVM_FLAG=""
    [ -e /dev/kvm ] && [ -w /dev/kvm ] && KVM_FLAG="-enable-kvm"
    QEMU_FLAGS="-m 4096 -smp 2 $KVM_FLAG -cdrom $ISO_PATH -boot d -nographic -serial file:$LOG_FILE"
fi

echo "[*] Launching $QEMU_BIN..."
$QEMU_BIN $QEMU_FLAGS &
QEMU_PID=$!

trap "kill -9 $QEMU_PID 2>/dev/null || true" EXIT

PASSED=0
for ((i=1; i<=TIMEOUT_SEC; i++)); do
    if [ -f "$LOG_FILE" ]; then
        if grep -q -E "(SS4 OS|login:|Debian GNU/Linux)" "$LOG_FILE"; then
            echo "[✓] Boot success signal captured after ${i} seconds!"
            PASSED=1
            break
        fi
    fi
    sleep 1
done

if [ $PASSED -eq 1 ]; then
    echo "[✓] PASS: ISO successfully reached live bootloader/kernel!"
    exit 0
else
    echo "[!] FAIL: System did not emit expected boot banners within ${TIMEOUT_SEC} seconds."
    tail -n 20 "$LOG_FILE" 2>/dev/null || true
    exit 1
fi
