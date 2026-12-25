# SS4 OS Privacy & Data Transparency Policy

**SS4 Studios — SS4 OS Operating System**  
**Effective Date: November 23, 2026**

### 1. Zero Commercial Telemetry Guarantee
SS4 OS is built strictly with zero commercial telemetry, analytics, ad tracking, or user fingerprinting. No data regarding your personal files, browsing behavior, system metrics, or keyboard input is collected or transmitted to SS4 Studios or any third party.

### 2. Optional Diagnostic Reporting
Users may explicitly opt in to local crash logs within the SS4 Settings app (`ss4-settings`). If activated, diagnostic crash logs remain stored locally on your device (`~/.local/share/ss4-os/logs/`) and are never automatically transmitted over the network without explicit user initiation.

### 3. Network Connections
SS4 OS establishes network connections only for:
- Operating system and security package updates (Debian official mirrors and SS4 signed APT repos).
- Explicit user network actions (browsing in Firefox, downloading applications in SS4 Store).
- Network time protocol (NTP) synchronization.

### 4. Firewall Protection
By default, the Uncomplicated Firewall (UFW) is enabled with an incoming deny policy to prevent unsolicited inbound network scans.
