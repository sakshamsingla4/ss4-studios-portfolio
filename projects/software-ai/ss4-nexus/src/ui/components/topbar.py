"""
SS4 NEXUS - Top Bar / Header Component
"""

from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QLabel, QPushButton, QLineEdit, QFrame
)
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QFont
from datetime import datetime

from src.core.constants import *


class TopBar(QWidget):
    """Global top navigation bar."""

    search_requested = Signal(str)
    settings_requested = Signal()
    notifications_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self._setup_clock()

    def _setup_ui(self):
        self.setObjectName("TopBar")
        self.setFixedHeight(56)
        self.setStyleSheet(f"""
            QWidget#TopBar {{
                background-color: {COLOR_BG_PANEL};
                border-bottom: 1px solid {COLOR_BORDER};
            }}
            QLabel#PageTitle {{
                color: {COLOR_TEXT_PRIMARY};
                font-size: 16px;
                font-weight: 700;
                letter-spacing: 1px;
            }}
            QLabel#ClockLabel {{
                color: {COLOR_TEXT_DIM};
                font-size: 11px;
                font-family: 'Consolas', monospace;
            }}
        """)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 0, 16, 0)
        layout.setSpacing(12)

        # Page title
        self._title = QLabel("NEXUS CORE")
        self._title.setObjectName("PageTitle")
        layout.addWidget(self._title)

        layout.addStretch()

        # Global search
        self._search = QLineEdit()
        self._search.setPlaceholderText("🔍  Search all departments...")
        self._search.setFixedWidth(280)
        self._search.setStyleSheet(f"""
            QLineEdit {{
                background-color: {COLOR_BG_CARD};
                color: {COLOR_TEXT_PRIMARY};
                border: 1px solid {COLOR_BORDER};
                border-radius: 20px;
                padding: 5px 14px;
                font-size: 12px;
            }}
            QLineEdit:focus {{
                border-color: {COLOR_ACCENT_CYAN};
            }}
        """)
        self._search.returnPressed.connect(lambda: self.search_requested.emit(self._search.text()))
        layout.addWidget(self._search)

        # Clock
        self._clock = QLabel("")
        self._clock.setObjectName("ClockLabel")
        layout.addWidget(self._clock)

        # Separator
        sep = QFrame()
        sep.setFrameShape(QFrame.VLine)
        sep.setStyleSheet(f"color: {COLOR_BORDER};")
        layout.addWidget(sep)

        # Notification button
        self._notif_btn = QPushButton("🔔")
        self._notif_btn.setFixedSize(36, 36)
        self._notif_btn.setStyleSheet(self._icon_btn_style())
        self._notif_btn.setToolTip("Notifications")
        self._notif_btn.clicked.connect(self.notifications_requested.emit)
        layout.addWidget(self._notif_btn)

        # Settings button
        self._settings_btn = QPushButton("⚙")
        self._settings_btn.setFixedSize(36, 36)
        self._settings_btn.setStyleSheet(self._icon_btn_style())
        self._settings_btn.setToolTip("Settings")
        self._settings_btn.clicked.connect(self.settings_requested.emit)
        layout.addWidget(self._settings_btn)

    def _icon_btn_style(self):
        return f"""
            QPushButton {{
                background-color: {COLOR_BG_CARD};
                color: {COLOR_TEXT_SECONDARY};
                border: 1px solid {COLOR_BORDER};
                border-radius: 18px;
                font-size: 14px;
            }}
            QPushButton:hover {{
                background-color: {COLOR_ACCENT_CYAN}22;
                color: {COLOR_ACCENT_CYAN};
                border-color: {COLOR_ACCENT_CYAN};
            }}
        """

    def _setup_clock(self):
        self._tick()
        t = QTimer(self)
        t.timeout.connect(self._tick)
        t.start(1000)

    def _tick(self):
        now = datetime.now()
        self._clock.setText(now.strftime("%a %d %b  %H:%M:%S"))

    def set_title(self, title: str):
        self._title.setText(title.upper())

    def set_notification_badge(self, count: int):
        self._notif_btn.setText(f"🔔 {count}" if count > 0 else "🔔")
