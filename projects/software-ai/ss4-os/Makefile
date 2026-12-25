.PHONY: all help check-deps packages iso-amd64 iso-i386 iso-all clean clean-all test-qemu-amd64 test-qemu-i386 checksums

VERSION ?= 1.0.0
BUILD_DATE ?= $(shell date +%Y%m%d)
OUTPUT_DIR ?= output

all: help

help:
	@echo "=================================================="
	@echo "           SS4 OS Build Orchestrator              "
	@echo "=================================================="
	@echo "  make check-deps       - Verify build tools in environment"
	@echo "  make packages         - Build all SS4 .deb packages"
	@echo "  make iso-amd64        - Build SS4 OS 64-bit Full Live ISO"
	@echo "  make iso-i386         - Build SS4 OS 32-bit Lite Live ISO"
	@echo "  make iso-all          - Build both architectures"
	@echo "  make checksums        - Generate release checksums"
	@echo "  make test-qemu-amd64  - Launch 64-bit ISO in QEMU"
	@echo "  make test-qemu-i386   - Launch 32-bit ISO in QEMU"
	@echo "  make clean            - Clean build work directories"
	@echo "  make clean-all        - Clean build work dirs and output ISOs"
	@echo "=================================================="

check-deps:
	@echo "[*] Checking build dependencies..."
	@which lb >/dev/null 2>&1 || (echo "[!] ERROR: live-build (lb) not found. Run: sudo apt install live-build" && exit 1)
	@which debootstrap >/dev/null 2>&1 || (echo "[!] ERROR: debootstrap not found. Run: sudo apt install debootstrap" && exit 1)
	@which xorriso >/dev/null 2>&1 || (echo "[!] ERROR: xorriso not found. Run: sudo apt install xorriso" && exit 1)
	@which mksquashfs >/dev/null 2>&1 || (echo "[!] ERROR: squashfs-tools not found. Run: sudo apt install squashfs-tools" && exit 1)
	@echo "[✓] All essential host build tools are present!"

packages:
	@echo "[*] Packaging SS4 applications and system services..."
	@bash build/scripts/build-packages.sh

iso-amd64: check-deps packages
	@echo "[*] Starting SS4 OS 64-bit (amd64) ISO generation..."
	@bash build/scripts/build-iso.sh amd64 $(VERSION) $(BUILD_DATE)

iso-i386: check-deps packages
	@echo "[*] Starting SS4 OS 32-bit (i386) ISO generation..."
	@bash build/scripts/build-iso.sh i386 $(VERSION) $(BUILD_DATE)

iso-all: iso-amd64 iso-i386
	@echo "[✓] Multi-architecture build complete!"

checksums:
	@echo "[*] Generating release checksums..."
	@cd $(OUTPUT_DIR) 2>/dev/null && sha256sum *.iso > SHA256SUMS 2>/dev/null || true
	@cd $(OUTPUT_DIR) 2>/dev/null && md5sum *.iso > MD5SUMS 2>/dev/null || true
	@echo "[✓] Checksums stored in $(OUTPUT_DIR)/"

test-qemu-amd64:
	@bash tests/boot/boot-test.sh output/ss4-os-$(VERSION)-amd64-*.iso amd64 180

test-qemu-i386:
	@bash tests/boot/boot-test.sh output/ss4-os-lite-$(VERSION)-i386-*.iso i386 180

clean:
	@echo "[*] Cleaning live-build working directories..."
	@rm -rf build/work-amd64 build/work-i386

clean-all: clean
	@echo "[*] Cleaning ISO output directory..."
	@rm -rf $(OUTPUT_DIR)
