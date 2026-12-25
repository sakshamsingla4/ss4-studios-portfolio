# SS4 OS Build Environment Configuration Guide

## Option A: WSL on Windows (Debian)
```bash
# 1. Update and install prerequisite live-build toolchain
sudo apt update
sudo apt install -y live-build debootstrap xorriso squashfs-tools make python3 git ufw

# 2. Enter workspace
cd /mnt/c/Users/win/Desktop/SS4\ OS/ss4-os

# 3. Verify toolchain
make check-deps

# 4. Generate packages & ISO
make packages
make iso-amd64
```

## Option B: Clean Debian 12 Virtual Machine
Boot a Debian 12 Minimal VM, install the same dependencies, clone the workspace, and run `make iso-all`.\n