# SS4 OS

> "A real, everyday computer that feels like living inside an anime world."

SS4 OS is an anime-themed desktop operating system by **SS4 Studios** (Owner: Saksham Singla).
It pairs a stable, driver-rich Linux operating system base with a proprietary, anime-aesthetic desktop layer featuring original characters, sound themes, an interactive mascot assistant, and the game-like SS4 System Window.

---

## 🚀 Editions

| Edition | Architecture | Min RAM | Recommended RAM | Target Hardware |
| :--- | :--- | :--- | :--- | :--- |
| **SS4 OS Lite (32-bit)** | i686 (with PAE) | 1 GB | 2 GB | Legacy PCs (10–15 years old), netbooks |
| **SS4 OS (64-bit)** | x86-64 | 4 GB | 8 GB | Modern laptops & workstations |

Both editions are produced from a unified codebase and package tree.

---

## ⛩️ The 4 SS4 Realms

SS4 OS features an instant, live world-switching system known as **Realms**:
1. **Nexus** *(Default)*: Futuristic sci-fi HUD, neon cyan/violet, glass panels, particle rings.
2. **Shadow Village**: Dark action anime, charcoal & crimson, ink brush-strokes, smoke transitions.
3. **Arcane**: Fantasy system world, royal blue & gold, rune borders, floating status windows.
4. **Sakura**: Cozy pastel anime, soft cream & cherry blossom pink, gentle acoustics.

---

## 🛠️ Technical Architecture

```text
+-------------------------------------------------------+
|  SS4 Apps (Store, Settings, Manga Reader, Media, ...)  |  Proprietary (SS4 EULA)
+-------------------------------------------------------+
|  SS4 Desktop Shell + Theme Engine + Mascot Companion  |  Proprietary (SS4 EULA)
+-------------------------------------------------------+
|  Display Server / Compositor (X11 / Wayland)          |  Open Source
+-------------------------------------------------------+
|  System Services (systemd, NetworkManager, PipeWire)  |  Open Source
+-------------------------------------------------------+
|  Base Packages (Debian 12 Bookworm, i386 / amd64)     |  Open Source (Debian)
+-------------------------------------------------------+
|  Linux Kernel                                         |  GPL-2.0 (Source provided)
+-------------------------------------------------------+
```

---

## 📦 Building SS4 OS

### Requirements
- Debian 12 (or WSL2 Debian / VM)
- `live-build`, `debootstrap`, `xorriso`, `squashfs-tools`
- `make`, `python3`

### Build Commands
```bash
# Verify build environment dependencies
make check-deps

# Build all SS4 proprietary .deb packages
make packages

# Build 64-bit ISO
make iso-amd64

# Build 32-bit Lite ISO
make iso-i386

# Build both ISOs
make iso-all
```

---

## 🧪 Testing in Virtual Machines

```bash
# Test 64-bit ISO in QEMU
make test-qemu-amd64

# Test 32-bit ISO in QEMU
make test-qemu-i386

# Automated QEMU headless boot verification
./tests/boot/boot-test.sh output/ss4-os-1.0.0-amd64.iso amd64 120
```

---

## 📜 Legal & Compliance

- **SS4 Shell, Apps, Themes, and Artwork**: Proprietary © 2026 SS4 Studios. Governed by the SS4 OS EULA (`docs/legal/EULA.md`).
- **Linux Kernel & Base Tools**: Distributed under GPL-2.0 and respective open source licenses. Corresponding source offers are located in `docs/legal/SOURCE_OFFER.md`.
- **IP Guarantee**: All characters, logos, soundscapes, and wallpapers are original creations of SS4 Studios. No copyrighted third-party anime assets are used.

© 2026 SS4 Studios. Designed & Developed by Saksham Singla.\n