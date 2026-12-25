---
name: ss4-arduino-serial-templates
description: Use when building SS4 Studios Arduino Uno/Nano hardware nodes connected to Windows PCs via pyserial and pyautogui.
---

# SS4 Studios Hardware-to-PC Templates
- **Core Rule:** Always verify wiring pinouts and baud rates before running serial automation.
- **Bundled Files:**
  - Use `templates/arduino_rfid_node.ino` for debounced serial trigger firmware.
  - Use `templates/pc_serial_lock.py` for Windows serial event listening.
