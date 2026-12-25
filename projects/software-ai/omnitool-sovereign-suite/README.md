# SS4 Studios OmniTool Sovereign Suite

**Developer / Brand:** SS4 Studios  
**Architect:** Saksham Singla  
**Version:** 1.0.0.0  
**License:** Proprietary / Sovereign Suite  

---

## 1. Product Vision & Architecture

The **SS4 Studios OmniTool Sovereign Suite** is a high-performance, 100% offline desktop productivity workstation and media powerhouse. Engineered specifically for privacy-conscious users, developers, office workers, students, and content creators, it unifies mission-critical workflows into a single standalone workstation.

### Zero-Browser Tab Enforcement (Mandatory Standalone Window)
Unlike standard web apps, the Python Eel backend is configured with native standalone flags (`--app=http://localhost:PORT/index.html`, `--window-size=1360,860`, `--disable-extensions`). The application launches directly inside a clean, borderless native window with zero URL bars, zero search boxes, and zero browser tabs.

---

## 2. Core End-User Modules

### 📑 Module 1: PaperTrail PDF & Document Studio
* **Merge PDFs:** Reorder and join unlimited PDF documents offline.
* **Split & Extract:** Extract custom page ranges (`1-4, 7, 9-12`) or split entire documents into standalone single-page files.
* **OCR & Text Extraction:** Digital text extraction paired with automatic OCR fallback for scanned imagery and receipts.
* **Batch Compression:** Content stream optimization and compression to reduce document weight for emailing.
* **Security & Passwords:** 128/256-bit AES encryption password locking and instant password removal for unlocked copies.
* **Watermark Overlay:** Stamp security banners ("CONFIDENTIAL", "SS4 STUDIOS", or custom text) with controllable angles and opacity.

### 🎬 Module 2: MediaForge Multimedia Converter & Processor
* **Hardware-Accelerated Video Compression:** Automatic detection of GPU hardware encoding engines (Intel QuickSync `h264_qsv`, NVIDIA NVENC `h264_nvenc`, AMD AMF `h264_amf`, Windows Media Foundation `h264_mf`) alongside high-speed multi-core CPU presets (`ultrafast`, `veryfast`, `fast`, `medium`). Compresses 4K/1080p video up to 10x faster with full `-threads 0` CPU utilization.
* **Audio Format Transcoder:** Fast format conversion and soundtrack extraction across MP3, WAV, AAC, OGG, and FLAC.
* **Animated GIF Studio:** Video clip conversion to smooth, high-fps GIFs with an optimized 256-color palette.
* **Batch Image Processor:** Batch conversion between PNG, JPEG, WebP, BMP, and ICO; custom resizing; rotation; and privacy-preserving EXIF metadata stripping.

### 🛡️ Module 3: Apex Workspace & Secure Vault
* **AES-256-GCM Encrypted Vault:** Zero-cloud, local storage for sensitive notes and credentials with keys derived via PBKDF2 HMAC-SHA256 (100,000 iterations).
* **Distraction-Free Markdown Studio:** Live dual-pane markdown editor and renderer with word count and estimated reading time.
* **Smart Clipboard Tracker:** Real-time clipboard logger with instant search, item pinning, and one-click copy.
* **Zen Focus Mode:** One-click distraction-free writing environment.

### 💻 Module 4: DevForge Code & Utility Sandbox
* **Live RegEx Tester:** Pattern matching with match highlighting, capture group extraction, and preset patterns (Email, URL, IPv4, Phone, UUID, Hex).
* **JSON & YAML Studio:** Bi-directional JSON &harr; YAML converter, indentation formatter (2 or 4 spaces), minifier, and error diagnostics.
* **In-Memory SQL Sandbox:** Interactive SQLite database engine preloaded with sample relational datasets (`users`, `products`, `orders`) and query performance metrics.
* **Snippet Vault:** Searchable developer code vault with quick copy across multiple languages.

### ⚡ Module 5: System Telemetry & Hardware Hub
* **Real-Time Telemetry:** Live gauges and bars for CPU load (overall & per core), RAM consumption, disk drive volumes, and top 5 processes.
* **Local Network Diagnostics:** Active adapter inspection (IPv4, IPv6, MAC), ping latency diagnostic, and TCP port availability tester.
* **Hardware Prototyping Hub:** Automatic COM/Serial port scanner, baud rate selector, and terminal logger for Arduino, ESP32, and Raspberry Pi Pico prototypes.

### 🧩 Module 6: Plugin Architecture & Modular Extension Hub
* **Modular Community & Official Extensions:** Complete offline plugin system allowing users to extend the suite with new tools.
* **Website Download & One-Click Install:** Users can download `.zip` plugin archives from your website and install them with one click or drag & drop into the `plugins/` directory.
* **Included Sample Plugin:** `Text & Hash PowerTools` (`plugins/ss4-text-utility-suite` / `plugins/ss4_sample_plugin_text_suite.zip`) featuring multi-casing transformations, cryptographic hashes (MD5, SHA-1, SHA-256, SHA-512), Base64 encoding/decoding, and live word/character analytics.
* **Safe Sandbox & Lifecycle:** Enable/disable toggles, safe zip extraction with directory traversal protection, and dynamic Python backend hooks (`backend.py`).

---

## 3. Store Asset Compliance (Microsoft Store Policy 10.1.1.1)

Microsoft Partner Center strictly prohibits default or generic placeholder tiles under **Policy 10.1.1.1**.
The Suite includes custom, procedurally generated high-resolution assets displaying the **SS4 Studios** brand emblem:
* **Square Tile:** `150x150` px PNG (`store_assets/Square150x150Logo.png` + `scale-200`)
* **Wide Tile:** `310x150` px PNG (`store_assets/Wide310x150Logo.png` + `scale-200`)
* **Square Target Logo:** `44x44` px PNG (`store_assets/Square44x44Logo.png` + `targetsize-44`, `targetsize-256`, and unplated)
* **Store Logo:** `50x50` px PNG (`store_assets/StoreLogo.png` + `scale-200`)
* **App Badge:** `24x24` px PNG (`store_assets/BadgeLogo.png` + `scale-200`)
* **Splash Screen:** `620x300` px PNG (`store_assets/SplashScreen.png` + `1240x600`)
* **Windows Icon:** `icon.ico` (multi-resolution 16 to 256 px)

---

## 4. Zero-Cost Build & Packaging Pipeline

To run the automated packaging pipeline from source to installer:

```bash
python build_suite.py
```

This single command performs:
1. **Brand Asset Generation:** Verifies all icons against Microsoft Store Policy 10.1.1.1.
2. **PyInstaller Compilation:** Produces `--onedir` distribution in `dist/SS4StudiosOmniToolSovereignSuite`.
3. **NSIS Setup Executable:** Compiles `dist/SS4StudiosOmniToolSovereignSuite_Setup.exe` with desktop & start menu shortcuts.
4. **MSIX Container:** Bundles `dist/SS4StudiosOmniToolSovereignSuite.msix` using Windows SDK `makeappx.exe`.
5. **Pre-Submission QA:** Audits `AppxManifest.xml` and validates all asset bindings.

---

## 5. Development & Standalone Launch

To run the application directly in standalone desktop mode during development:

```bash
python app.py
```
