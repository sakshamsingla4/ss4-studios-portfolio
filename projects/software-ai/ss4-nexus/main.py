"""
SS4 NEXUS - Application Entry Point
"""

import sys
import os
import logging
from pathlib import Path

# ── Ensure project root is on sys.path ──────────────────────────────────────
ROOT = Path(__file__).parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# ── App data directory setup ────────────────────────────────────────────────
APP_DATA_DIR = os.path.join(os.environ.get("APPDATA", str(ROOT)), "SS4Studios", "NEXUS")
os.makedirs(APP_DATA_DIR, exist_ok=True)
DB_PATH   = os.path.join(APP_DATA_DIR, "nexus.db")
LOG_DIR   = os.path.join(APP_DATA_DIR, "logs")

# ── Bootstrap logging early ──────────────────────────────────────────────────
from src.core.logger import setup_logging
setup_logging(LOG_DIR)
logger = logging.getLogger("SS4NEXUS")

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from src.core.database import db
from src.core.settings_manager import settings
from src.ui.splash import SplashScreen
from src.ui.main_window import MainWindow
from src.ui.theme import get_main_stylesheet


def main():
    logger.info("=" * 60)
    logger.info(f"  SS4 NEXUS v1.0.0 starting")
    logger.info("=" * 60)

    # High-DPI
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("SS4 NEXUS")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("SS4 Studios")
    app.setOrganizationDomain("ss4studios.app")

    # Default font
    font = QFont("Segoe UI", 10)
    app.setFont(font)

    # Initialize core services
    logger.info("Initializing database...")
    db.initialize(DB_PATH)
    logger.info("Initializing settings...")
    settings.initialize(db)

    # Apply theme
    accent = settings.get("accent_color", "#00d4ff")
    app.setStyleSheet(get_main_stylesheet(accent))

    # Show splash
    splash = SplashScreen()

    main_win = None

    def on_splash_finished():
        nonlocal main_win
        main_win = MainWindow()
        main_win.show()
        logger.info("Main window shown.")

    splash.finished.connect(on_splash_finished)
    splash.show()

    logger.info("Event loop starting.")
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
