"""
SS4 NEXUS - Application Constants
"""

APP_NAME = "SS4 NEXUS"
APP_VERSION = "1.0.0"
APP_BUILD = "2024.1"
APP_TAGLINE = "One System. Infinite Possibilities."
STUDIO_NAME = "SS4 Studios"
STUDIO_TAGLINE = "Free Forever. Offline First. Built to Expand."

DB_NAME = "nexus.db"
DB_VERSION = 1

# Department IDs
DEPT_NEXUS_CORE    = "nexus_core"
DEPT_PULSE         = "pulse"
DEPT_SENTINEL      = "sentinel"
DEPT_DEVFORGE      = "devforge"
DEPT_FILE_COMMAND  = "file_command"
DEPT_SPACEVISION   = "spacevision"
DEPT_ARCHIVE       = "archive"
DEPT_AUTOMATA      = "automata"
DEPT_FLOW          = "flow"
DEPT_NETWATCH      = "netwatch"
DEPT_CLIPBOARD_X   = "clipboard_x"
DEPT_SCREENLAB     = "screenlab"
DEPT_MEDIA_HUB     = "media_hub"
DEPT_PDF_STUDIO    = "pdf_studio"
DEPT_TEXT_LAB      = "text_lab"
DEPT_SYSTEM_CARE   = "system_care"
DEPT_PASSWORD_VAULT= "password_vault"
DEPT_DATA_LAB      = "data_lab"
DEPT_GAME_CENTER   = "game_center"
DEPT_SETTINGS      = "nexus_settings"

DEPARTMENTS = [
    {"id": DEPT_NEXUS_CORE,     "name": "NEXUS CORE",      "icon": "⬡",  "desc": "Central command dashboard"},
    {"id": DEPT_PULSE,          "name": "PULSE",            "icon": "📊",  "desc": "Real-time system monitoring"},
    {"id": DEPT_SENTINEL,       "name": "SENTINEL",         "icon": "🛡",  "desc": "Security inspection utilities"},
    {"id": DEPT_DEVFORGE,       "name": "DEVFORGE",         "icon": "⚙",  "desc": "Developer toolkit"},
    {"id": DEPT_FILE_COMMAND,   "name": "FILE COMMAND",     "icon": "📁",  "desc": "Advanced file management"},
    {"id": DEPT_SPACEVISION,    "name": "SPACEVISION",      "icon": "💾",  "desc": "Storage intelligence"},
    {"id": DEPT_ARCHIVE,        "name": "ARCHIVE",          "icon": "🗂",  "desc": "Knowledge management"},
    {"id": DEPT_AUTOMATA,       "name": "AUTOMATA",         "icon": "🤖",  "desc": "Desktop automation"},
    {"id": DEPT_FLOW,           "name": "FLOW",             "icon": "✅",  "desc": "Personal productivity"},
    {"id": DEPT_NETWATCH,       "name": "NETWATCH",         "icon": "🌐",  "desc": "Network utilities"},
    {"id": DEPT_CLIPBOARD_X,    "name": "CLIPBOARD X",      "icon": "📋",  "desc": "Clipboard management"},
    {"id": DEPT_SCREENLAB,      "name": "SCREENLAB",        "icon": "🖥",  "desc": "Screenshot utilities"},
    {"id": DEPT_MEDIA_HUB,      "name": "MEDIA HUB",        "icon": "🎵",  "desc": "Local media management"},
    {"id": DEPT_PDF_STUDIO,     "name": "PDF STUDIO",       "icon": "📄",  "desc": "PDF utility suite"},
    {"id": DEPT_TEXT_LAB,       "name": "TEXT LAB",         "icon": "✍",  "desc": "Writing and text tools"},
    {"id": DEPT_SYSTEM_CARE,    "name": "SYSTEM CARE",      "icon": "🔧",  "desc": "Maintenance utilities"},
    {"id": DEPT_PASSWORD_VAULT, "name": "PASSWORD VAULT",   "icon": "🔐",  "desc": "Encrypted credential manager"},
    {"id": DEPT_DATA_LAB,       "name": "DATA LAB",         "icon": "📈",  "desc": "Data inspection tools"},
    {"id": DEPT_GAME_CENTER,    "name": "GAME CENTER",      "icon": "🎮",  "desc": "Game library and launcher"},
    {"id": DEPT_SETTINGS,       "name": "SETTINGS",         "icon": "⚙️",  "desc": "Application configuration"},
]

# Colour palette
COLOR_BG_DEEP       = "#080d1a"
COLOR_BG_PANEL      = "#0d1627"
COLOR_BG_CARD       = "#111e36"
COLOR_ACCENT_CYAN   = "#00d4ff"
COLOR_ACCENT_BLUE   = "#0099ff"
COLOR_ACCENT_PURPLE = "#7b2fff"
COLOR_TEXT_PRIMARY  = "#e8f4ff"
COLOR_TEXT_SECONDARY= "#7a9abf"
COLOR_TEXT_DIM      = "#3d5a7a"
COLOR_BORDER        = "#1a2d4a"
COLOR_BORDER_GLOW   = "#00d4ff44"
COLOR_SUCCESS       = "#00ff88"
COLOR_WARNING       = "#ffaa00"
COLOR_DANGER        = "#ff4466"

# Aliases for convenience
BG_DEEP       = COLOR_BG_DEEP
BG_PANEL      = COLOR_BG_PANEL
BG_CARD       = COLOR_BG_CARD
ACCENT_CYAN   = COLOR_ACCENT_CYAN
ACCENT_BLUE   = COLOR_ACCENT_BLUE
ACCENT_PURPLE = COLOR_ACCENT_PURPLE
TEXT_PRIMARY  = COLOR_TEXT_PRIMARY
TEXT_SECONDARY= COLOR_TEXT_SECONDARY
TEXT_DIM      = COLOR_TEXT_DIM
BORDER        = COLOR_BORDER
BORDER_GLOW   = COLOR_BORDER_GLOW
SUCCESS       = COLOR_SUCCESS
WARNING       = COLOR_WARNING
DANGER        = COLOR_DANGER

