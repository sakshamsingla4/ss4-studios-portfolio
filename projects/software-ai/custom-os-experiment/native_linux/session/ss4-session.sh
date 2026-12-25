#!/usr/bin/env bash
# ========================================================
# SS4 Studios Custom OS - Native Linux Session Starter
# Boots the native C Zero-Gravity Compositor & Shell
# ========================================================

BIN_DIR="/usr/local/bin"
if [ ! -f "${BIN_DIR}/ss4-wm" ]; then
    BIN_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../bin" && pwd)"
fi

echo "=========================================================="
echo " Starting SS4 Studios Native Desktop Session..."
echo " Compositor: ${BIN_DIR}/ss4-wm"
echo " Panel:      ${BIN_DIR}/ss4-panel"
echo "=========================================================="

# Set deep space background
if command -v xsetroot >/dev/null 2>&1; then
    xsetroot -solid "#030712"
fi

# Launch SS4 Native Top HUD Panel
"${BIN_DIR}/ss4-panel" &
PANEL_PID=$!

# Spawn initial native applications
if command -v xterm >/dev/null 2>&1; then
    sleep 0.2
    xterm -title "SS4 COMMAND CORE // TERMINAL" \
          -bg "#030712" -fg "#00F3FF" -cr "#FFAA00" \
          -geometry 85x24+50+60 +sb &
fi

# Hand over to Native Zero-Gravity Window Manager
exec "${BIN_DIR}/ss4-wm"
