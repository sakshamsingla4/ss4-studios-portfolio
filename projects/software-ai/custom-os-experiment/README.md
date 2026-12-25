# SS4 Studios Custom OS (Sci-Fi Zero-G Edition)

Created by **SS4 Studios** and **Saksham**, Creator & Founder.

This portfolio copy contains reviewed source files only. Generated binaries,
installer packages, disk images, and unverified artwork are not included.
Build and boot steps below are descriptive and have not been executed here.

A complete operating system ecosystem engineered from bare-metal x86 to hardware-accelerated userland:
1. **Bare-Metal x86 Multiboot Microkernel** (`kernel/ss4_kernel.bin`) with built-in hardware drivers, physics engine, and native apps.
2. **Native Linux OS Distribution** (`dist/ss4-studios-os_1.0.0_amd64.deb` & `dist/ss4-studios-os-live.iso`).
3. **120Hz Hardware-Accelerated Zero-Gravity Desktop Environment** with 6-DOF physics, procedural spatial audio, and SS4 Studios tool suite.

---

## 🚀 Architectural Layers Overview

```
┌────────────────────────────────────────────────────────────────────────┐
│                   SS4 STUDIOS OPERATING SYSTEM SUITE                   │
├────────────────────────────────────────────────────────────────────────┤
│ 1. USERLAND ENVIRONMENT                                                │
│    • 6-DOF Zero-G Physics: Fling inertia, momentum, boundary bounce   │
│    • Procedural Spatial Audio: Real-time Web Audio API synthesis       │
│    • 120Hz Compositor: Warp starfield, perspective grid, CRT scanlines │
│    • 4 Core Apps: Command Core, Telemetry Radar, Dev Hub, Control Deck │
├────────────────────────────────────────────────────────────────────────┤
│ 2. LINUX OS DISTRIBUTION LAYER                                         │
│    • Native Debian Package: dist/ss4-studios-os_1.0.0_amd64.deb        │
│    • Bootable Live ISO: dist/ss4-studios-os-live.iso                   │
│    • Wayland / X11 Session: /usr/share/xsessions/ss4-os.desktop        │
│    • Appliance Kiosk Service: /etc/systemd/system/ss4-os.service       │
├────────────────────────────────────────────────────────────────────────┤
│ 3. BARE-METAL MULTIBOOT MICROKERNEL                                    │
│    • Kernel Binary: kernel/ss4_kernel.bin (ELF32 Multiboot compliant)  │
│    • Hardware Drivers: GDT, IDT (PIC remap), PIT 100Hz Timer, PS/2 Kbd │
│    • Video: 0xB8000 double-buffered text & window graphics engine      │
│    • Kernel Physics: Real-time velocity integration & boundary bounce  │
│    • Native Kernel Apps: SS4 Shell, CPU Telemetry, Float Module        │
│    • Bootable ISO: dist/ss4-baremetal-kernel.iso                       │
└────────────────────────────────────────────────────────────────────────┘
```

---

## ⚡ How to Run

### Option A: Run the Bare-Metal Microkernel (QEMU / VirtualBox)
After building the kernel with the project's build scripts, run:
```bash
qemu-system-i386 -kernel kernel/ss4_kernel.bin
```
* **Kernel Controls:**
  * `[TAB]` — Cycle active window
  * `[ARROWS]` — Fire zero-g directional thrusters on the floating module
  * `[ENTER]` — Execute kernel shell commands (`help`, `sysinfo`, `thrust`, `clear`, `reboot`, `halt`)

### Option B: Run the Zero-Gravity Desktop Environment
Serve this directory over HTTP (for example, `python -m http.server 8080`) and
open `http://localhost:8080/`. The batch launcher is Windows-specific.

### Option C: Run on Linux (WSL, Debian, Ubuntu)
```bash
ss4-os
```

---

## Build outputs

No bootable kernel, ISO, Debian package, or other generated distribution is part
of this source snapshot. Review the build scripts and test in a disposable VM
before producing or installing system images.

The web desktop simulation is available at
<https://sakshamsingla4.github.io/ss4-studios-portfolio/projects/software-ai/custom-os-experiment/>.
This browser simulation is not an installable or bootable operating system.
Download the simulation's source ZIP from
<https://sakshamsingla4.github.io/ss4-studios-portfolio/downloads/ss4-zero-g-desktop-simulation.zip>,
extract it, and serve the extracted folder over HTTP to run it locally.
