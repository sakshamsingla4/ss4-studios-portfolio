"""
aether_forge/eel_config.py
==========================
SS4 Studios — Aether-Forge Meta-Engine
Architect: Saksham Singla

Eel initialisation configuration module.

``get_eel_kwargs()`` returns the full kwargs dict suitable for passing
directly to ``eel.start(**get_eel_kwargs())``.  It performs browser/renderer
detection at call-time so the best available native-window renderer is chosen
automatically.

Renderer priority:
  1. Chrome / Chromium — launched in ``--app`` mode (no browser chrome)
  2. Microsoft Edge   — same --app mode flag
  3. pywebview        — truly native WebView2 window on Windows
  4. Last resort: default browser (opens a tab, not ideal)

Window spec:
  Size:    1400 × 900 px
  Title:   SS4 Studios Aether-Forge Meta-Engine
  Centred: yes (Eel handles this via the size hint)
"""

from __future__ import annotations

import logging
import os
import shutil
import sys
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

WINDOW_WIDTH = 1400
WINDOW_HEIGHT = 900
WINDOW_TITLE = "SS4 Studios Aether-Forge Meta-Engine"

# Relative to project root (where main.py sits).
WEB_DIR = "web"
INDEX_PAGE = "index.html"


# ---------------------------------------------------------------------------
# Browser / renderer detection
# ---------------------------------------------------------------------------

# Common executable names for Chromium-family browsers, in preference order.
_CHROME_CANDIDATES = [
    "google-chrome",
    "google-chrome-stable",
    "chromium",
    "chromium-browser",
    "brave-browser",
]

_EDGE_CANDIDATES = [
    "msedge",
    "microsoft-edge",
    "microsoft-edge-stable",
]

# On Windows, we also check the well-known installation paths.
_WIN_CHROME_PATHS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files\Chromium\Application\chrome.exe",
]

_WIN_EDGE_PATHS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]


def _find_executable(candidates: list[str], win_paths: list[str] | None = None) -> str | None:
    """Return the full path to the first found executable, or None."""
    for name in candidates:
        path = shutil.which(name)
        if path:
            return path

    if sys.platform == "win32" and win_paths:
        for path in win_paths:
            if os.path.isfile(path):
                return path

    return None


def _find_chrome() -> str | None:
    return _find_executable(_CHROME_CANDIDATES, _WIN_CHROME_PATHS)


def _find_edge() -> str | None:
    return _find_executable(_EDGE_CANDIDATES, _WIN_EDGE_PATHS)


def _pywebview_available() -> bool:
    """Return True if pywebview is importable."""
    try:
        import webview  # noqa: F401,PLC0415
        return True
    except ImportError:
        return False


# ---------------------------------------------------------------------------
# App URL construction
# ---------------------------------------------------------------------------

def _build_app_url(port: int = 8000) -> str:
    """Return the localhost URL for the Eel index page.

    Eel uses a local HTTP server on *port* (default 8000).  The ``--app=``
    flag for Chrome/Edge requires the full URL.
    """
    return f"http://localhost:{port}/{INDEX_PAGE}"


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_eel_kwargs(port: int = 8000, close_callback: Any = None) -> dict:
    """Build and return the kwargs dict for ``eel.start()``.

    Args:
        port:           The local HTTP port Eel will listen on.
        close_callback: Optional callable invoked when the window closes.
                        Defaults to None (Eel's built-in shutdown).

    Returns:
        A dict ready to be unpacked into ``eel.start(**kwargs)``.
    """
    app_url = _build_app_url(port)

    # ------------------------------------------------------------------
    # 1. Try Chrome / Chromium in --app mode (true borderless window)
    # ------------------------------------------------------------------
    chrome_path = _find_chrome()
    if chrome_path:
        logger.info("Renderer: Chrome/Chromium at %s", chrome_path)
        return {
            "startfile": INDEX_PAGE,
            "mode": "chrome-app",
            "host": "localhost",
            "port": port,
            "block": True,
            "jinja_templates": None,
            "close_callback": close_callback,
            "size": (WINDOW_WIDTH, WINDOW_HEIGHT),
            "position": None,                # Eel will centre automatically
            "geometry": {},
            "cmdline_args": [
                "--disable-extensions",
                "--disable-plugins",
                "--no-first-run",
                "--disable-default-apps",
                f"--app={app_url}",
                f"--window-size={WINDOW_WIDTH},{WINDOW_HEIGHT}",
            ],
        }

    # ------------------------------------------------------------------
    # 2. Try Microsoft Edge in --app mode
    # ------------------------------------------------------------------
    edge_path = _find_edge()
    if edge_path:
        logger.info("Renderer: Microsoft Edge at %s", edge_path)
        return {
            "startfile": INDEX_PAGE,
            "mode": "custom",
            "host": "localhost",
            "port": port,
            "block": True,
            "jinja_templates": None,
            "close_callback": close_callback,
            "size": (WINDOW_WIDTH, WINDOW_HEIGHT),
            "position": None,
            "geometry": {},
            "cmdline_args": [
                edge_path,
                "--disable-extensions",
                "--disable-plugins",
                "--no-first-run",
                f"--app={app_url}",
                f"--window-size={WINDOW_WIDTH},{WINDOW_HEIGHT}",
            ],
        }

    # ------------------------------------------------------------------
    # 3. Try pywebview (native WebView2 on Windows — zero browser chrome)
    # ------------------------------------------------------------------
    if _pywebview_available():
        logger.info("Renderer: pywebview (WebView2 / native OS WebView)")
        # When mode is None Eel skips starting a browser and relies on the
        # caller to open a window; here we set mode="user default" because
        # pywebview is managed separately in main.py.  However, some Eel
        # versions accept mode=None directly.
        return {
            "startfile": INDEX_PAGE,
            "mode": None,
            "host": "localhost",
            "port": port,
            "block": True,
            "jinja_templates": None,
            "close_callback": close_callback,
            "size": (WINDOW_WIDTH, WINDOW_HEIGHT),
            "position": None,
            "geometry": {},
            "cmdline_args": [],
            # Signal to main.py that it must open a pywebview window.
            "_use_pywebview": True,
            "_pywebview_title": WINDOW_TITLE,
        }

    # ------------------------------------------------------------------
    # 4. Last resort: open in the system's default browser
    # ------------------------------------------------------------------
    logger.warning(
        "No Chrome, Edge, or pywebview found. Falling back to default browser. "
        "The UI will open in a browser tab (not a native window)."
    )
    return {
        "startfile": INDEX_PAGE,
        "mode": "default",
        "host": "localhost",
        "port": port,
        "block": True,
        "jinja_templates": None,
        "close_callback": close_callback,
        "size": (WINDOW_WIDTH, WINDOW_HEIGHT),
        "position": None,
        "geometry": {},
        "cmdline_args": [],
    }


def get_window_title() -> str:
    """Return the canonical application window title."""
    return WINDOW_TITLE


def get_web_dir() -> Path:
    """Return the absolute path to the ``web/`` directory."""
    # This file lives at aether_forge/eel_config.py; web/ is a sibling of aether_forge/.
    return Path(__file__).parent.parent / WEB_DIR
