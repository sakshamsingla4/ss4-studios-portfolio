# =============================================================================
# SS4 Studios — Aether-Forge Meta-Engine
# main.py — Eel application entry point
# =============================================================================
# Launches the app as a true native borderless window with ZERO browser chrome
# (no address bar, no tabs, no navigation).
#
# Renderer priority:
#   1. Chrome / Chromium in --app mode   (eel, mode='chrome-app')
#   2. Electron                           (eel, mode='electron')
#   3. pywebview                          (platform-native WebView, no Eel UI)
#
# The public entry-point is run_native_window(), which probes availability and
# selects the best renderer automatically.
# =============================================================================

from __future__ import annotations

import os
import sys
import asyncio
import pathlib
import logging

# ---------------------------------------------------------------------------
# Third-party imports (all must be installed in the project environment)
# ---------------------------------------------------------------------------
import eel  # type: ignore

# ---------------------------------------------------------------------------
# Internal imports
# ---------------------------------------------------------------------------
from aether_forge import __app__, __version__
from aether_forge.config import (
    WEB_DIR,
    INDEX_HTML,
    WINDOW_WIDTH,
    WINDOW_HEIGHT,
    WINDOW_RESIZABLE,
    APP_TITLE,
    TELEMETRY_INTERVAL_SECONDS,
)
from aether_forge.utils.logger import get_logger
from aether_forge.swarm.orchestrator import MasterOrchestrator
from aether_forge.telemetry.monitor import TelemetryMonitor
import aether_forge.bridge as bridge

# ---------------------------------------------------------------------------
# Module-level logger
# ---------------------------------------------------------------------------
log: logging.Logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Eel initialisation — must happen before any @eel.expose decorators
# ---------------------------------------------------------------------------
# Eel serves everything under WEB_DIR as static assets.
eel.init(str(WEB_DIR))

# ---------------------------------------------------------------------------
# Global singletons (created once, shared across all Eel-exposed functions)
# ---------------------------------------------------------------------------
_orchestrator: MasterOrchestrator = MasterOrchestrator()
_telemetry: TelemetryMonitor      = TelemetryMonitor()


# ===========================================================================
# Eel-exposed API — callable from the JavaScript frontend
# ===========================================================================

@eel.expose
def run_goal(goal: str) -> dict:
    """
    Accept a natural-language goal from the UI, decompose it into sub-tasks,
    spin up clone agents, evaluate fitness, mutate failing prompts, and return
    a summary of the swarm run.

    Returns a JSON-serialisable dict with keys:
        status  : "ok" | "error"
        message : human-readable description
        report  : structured swarm-run report (or None on error)
    """
    log.info("UI called run_goal: %s", goal)
    try:
        # run_swarm is a coroutine; run it synchronously from Eel's thread.
        loop = asyncio.new_event_loop()
        report = loop.run_until_complete(_orchestrator.run_swarm(goal))
        loop.close()
        return {"status": "ok", "message": "Swarm run complete.", "report": report}
    except Exception as exc:
        log.exception("run_goal failed: %s", exc)
        return {"status": "error", "message": str(exc), "report": None}


@eel.expose
def get_telemetry_snapshot() -> dict:
    """
    Return the latest telemetry snapshot as a JSON-serialisable dict.
    Called periodically by the frontend dashboard.
    """
    return _telemetry.snapshot()


@eel.expose
def get_active_clones() -> list:
    """
    Return a list of currently active clone-agent descriptors.
    Each element is a dict with keys: id, name, status, fitness_score, task.
    """
    from aether_forge.swarm.registry import CloneRegistry
    registry = CloneRegistry.instance()
    return [a.to_dict() for a in registry.all_agents()]


@eel.expose
def get_lore(query: str) -> dict:
    """
    Query the Omniverse Lore Forge and return matching lore entries.
    """
    from aether_forge.lore.forge import LoreForge
    forge = LoreForge.instance()
    results = forge.query(query)
    return {"status": "ok", "results": results}


@eel.expose
def ingest_lore(source: str, content: str) -> dict:
    """
    Ingest a new piece of lore (from UI paste or file upload).
    source  — an identifier for where this lore came from (e.g. a URL or filename)
    content — raw text to embed and store
    """
    from aether_forge.lore.forge import LoreForge
    forge = LoreForge.instance()
    entry_id = forge.ingest(source=source, content=content)
    return {"status": "ok", "entry_id": entry_id}


@eel.expose
def app_info() -> dict:
    """Return basic application metadata for display in the UI."""
    return {"app": __app__, "version": __version__, "title": APP_TITLE}


# ===========================================================================
# Native-window launcher
# ===========================================================================

def _build_chrome_cmdline(index_url: str) -> list[str]:
    """
    Build the Chrome/Chromium command-line flags that strip all browser chrome
    and launch the app as a standalone native window.

    index_url — the full file:// or http:// URL that the --app= flag will open.
    """
    return [
        "--disable-extensions",
        "--disable-plugins",
        "--disable-translate",
        "--disable-features=TranslateUI",
        "--no-first-run",
        "--no-default-browser-check",
        f"--app={index_url}",
    ]


def _eel_index_url() -> str:
    """
    Construct the URL that Eel will serve for the index page.
    When Eel runs in chrome-app mode it starts its own local HTTP server on
    a random port; the URL is therefore http://localhost:<port>/<INDEX_HTML>.
    We approximate port 8000 as default; Eel overrides it at runtime.
    """
    # Eel exposes its port after start(), but we need the flag before that.
    # Using 0 here tells Chrome to open the Eel-generated URL; Eel rewrites
    # the --app= flag internally when it has selected a port, so we provide
    # a placeholder that is consistent with its behaviour.
    index_path = WEB_DIR / INDEX_HTML
    return index_path.as_uri()   # file:///... used as placeholder


def run_native_window() -> None:
    """
    Main launcher.  Tries renderers in priority order:
        1. Chrome/Chromium --app mode  (best — true native window)
        2. Electron                    (second best — requires electron npm pkg)
        3. pywebview                   (fallback — OS-native WebView, no Eel)
    """
    log.info("Aether-Forge %s starting — probing renderers …", __version__)

    # Start the real-time push thread for Eel bridge
    try:
        bridge.start_push_thread()
    except Exception as exc:
        log.warning("Could not start bridge push thread: %s", exc)

    # ------------------------------------------------------------------
    # Attempt 1: Chrome-app mode via Eel
    # ------------------------------------------------------------------
    try:
        index_url   = _eel_index_url()
        cmdline     = _build_chrome_cmdline(index_url)

        log.info("Attempting renderer: chrome-app")
        eel.start(
            INDEX_HTML,
            mode="chrome-app",
            cmdline_args=cmdline,
            size=(WINDOW_WIDTH, WINDOW_HEIGHT),
            port=0,            # let Eel pick a free port
            block=True,        # keep the main thread alive while the window is open
            close_callback=bridge.shutdown,
        )
        # If eel.start returns normally, the window was closed — exit cleanly.
        log.info("Chrome-app window closed — exiting.")
        return

    except Exception as exc:
        log.warning("chrome-app unavailable (%s) — trying edge / electron …", exc)

    # ------------------------------------------------------------------
    # Attempt 2: Microsoft Edge in --app mode (custom / native window)
    # ------------------------------------------------------------------
    try:
        from aether_forge.eel_config import _find_edge, _build_app_url
        edge_bin = _find_edge()
        if edge_bin:
            log.info("Attempting renderer: Microsoft Edge --app mode via %s", edge_bin)
            edge_args = [
                "--disable-extensions",
                "--disable-plugins",
                "--no-first-run",
                f"--window-size={WINDOW_WIDTH},{WINDOW_HEIGHT}",
            ]
            eel.start(
                INDEX_HTML,
                mode="custom",
                cmdline_args=[edge_bin] + edge_args,
                size=(WINDOW_WIDTH, WINDOW_HEIGHT),
                port=0,
                block=True,
                close_callback=bridge.shutdown,
            )
            log.info("Edge window closed — exiting.")
            return
    except Exception as exc:
        log.warning("Edge --app mode unavailable (%s) — trying electron …", exc)

    # ------------------------------------------------------------------
    # Attempt 3: Electron mode via Eel
    # ------------------------------------------------------------------
    try:
        log.info("Attempting renderer: electron")
        eel.start(
            INDEX_HTML,
            mode="electron",
            size=(WINDOW_WIDTH, WINDOW_HEIGHT),
            port=0,
            block=True,
            close_callback=bridge.shutdown,
        )
        log.info("Electron window closed — exiting.")
        return

    except Exception as exc:
        log.warning("electron unavailable (%s) — falling back to pywebview …", exc)

    # ------------------------------------------------------------------
    # Attempt 3: pywebview (platform-native WebView, no Eel chrome renderer)
    # ------------------------------------------------------------------
    try:
        import webview  # type: ignore   # pip install pywebview

        # Start Eel's HTTP server without opening any window (mode=None).
        # We pass block=False so control returns immediately after the server
        # is started, then hand the URL to pywebview.
        log.info("Starting Eel server in headless mode for pywebview …")
        eel.start(
            INDEX_HTML,
            mode=None,       # server-only: no renderer launched by Eel
            port=0,
            block=False,
            close_callback=bridge.shutdown,
        )

        # Retrieve the actual port Eel chose
        eel_port = eel._get_real_path(INDEX_HTML)[0] if hasattr(eel, "_get_real_path") else 8000
        url = f"http://localhost:{eel_port}/{INDEX_HTML}"

        log.info("Opening pywebview window at %s", url)
        webview.create_window(
            title=APP_TITLE,
            url=url,
            width=WINDOW_WIDTH,
            height=WINDOW_HEIGHT,
            resizable=WINDOW_RESIZABLE,
            frameless=False,  # keep OS window frame for resize handles
        )
        webview.start()
        log.info("pywebview window closed — exiting.")
        return

    except ImportError:
        log.error(
            "pywebview is not installed.  "
            "No renderer available.  "
            "Install one of: Google Chrome/Chromium, Electron, or pywebview."
        )
        sys.exit(1)
    except Exception as exc:
        log.exception("pywebview launch failed: %s", exc)
        sys.exit(1)


# ===========================================================================
# Script entry-point
# ===========================================================================

if __name__ == "__main__":
    run_native_window()
