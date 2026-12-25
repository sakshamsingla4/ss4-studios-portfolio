"""
SS4 NEXUS - NEXUS CORE Department
Central command dashboard with system overview, quick launch, and notifications.
"""

import psutil
from datetime import datetime

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QScrollArea, QGridLayout, QFrame, QSizePolicy
)

from src.core.constants import (
    APP_NAME, APP_VERSION, APP_BUILD, APP_TAGLINE, STUDIO_NAME,
    COLOR_BG_DEEP, COLOR_BG_PANEL, COLOR_BG_CARD,
    COLOR_ACCENT_CYAN, COLOR_TEXT_PRIMARY, COLOR_TEXT_SECONDARY,
    COLOR_TEXT_DIM, COLOR_BORDER, COLOR_SUCCESS, COLOR_WARNING, COLOR_DANGER,
    DEPARTMENTS
)
from src.core.database import db


CARD_STYLE = f"""
    QFrame {{
        background: {COLOR_BG_CARD};
        border: 1px solid {COLOR_BORDER};
        border-radius: 10px;
    }}
"""

SECTION_HEADER_STYLE = f"""
    color: {COLOR_ACCENT_CYAN};
    font-weight: 700;
    font-size: 13px;
"""

LAUNCH_BTN_STYLE = f"""
    QPushButton {{
        background: {COLOR_BG_CARD};
        border: 1px solid {COLOR_BORDER};
        border-radius: 8px;
        color: {COLOR_TEXT_PRIMARY};
        font-size: 11px;
        padding: 8px 4px;
        text-align: center;
    }}
    QPushButton:hover {{
        background: #162540;
        border: 1px solid {COLOR_ACCENT_CYAN};
        color: {COLOR_ACCENT_CYAN};
    }}
    QPushButton:pressed {{
        background: #0d1e36;
    }}
"""


def _section_label(text: str) -> QLabel:
    lbl = QLabel(text.upper())
    lbl.setStyleSheet(SECTION_HEADER_STYLE)
    lbl.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
    return lbl


class MetricCard(QFrame):
    """A single system metric card with glowing accent."""

    def __init__(self, title: str, unit: str = "%", parent=None):
        super().__init__(parent)
        self.setStyleSheet(CARD_STYLE)
        self.setMinimumSize(140, 90)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(4)

        self.title_lbl = QLabel(title.upper())
        self.title_lbl.setStyleSheet(f"color: {COLOR_TEXT_SECONDARY}; font-size: 10px; font-weight: 600; letter-spacing: 1px;")

        self.value_lbl = QLabel("--")
        self.value_lbl.setStyleSheet(f"color: {COLOR_ACCENT_CYAN}; font-size: 24px; font-weight: 700;")
        self.value_lbl.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))

        self.sub_lbl = QLabel(unit)
        self.sub_lbl.setStyleSheet(f"color: {COLOR_TEXT_DIM}; font-size: 10px;")

        layout.addWidget(self.title_lbl)
        layout.addWidget(self.value_lbl)
        layout.addWidget(self.sub_lbl)

    def set_value(self, value: str, sub: str = ""):
        self.value_lbl.setText(value)
        if sub:
            self.sub_lbl.setText(sub)


class NexusCoreWidget(QWidget):
    """
    NEXUS CORE - Central command dashboard.
    Displays system metrics, quick-launch grid, recent activity, and notifications.
    """

    navigate_to = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self._setup_timer()

    # ------------------------------------------------------------------ UI --

    def _setup_ui(self):
        self.setStyleSheet(f"background: {COLOR_BG_DEEP}; color: {COLOR_TEXT_PRIMARY};")
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(16)

        # Header
        root.addWidget(self._build_header())

        # Metrics row
        root.addWidget(_section_label("System Overview"))
        root.addLayout(self._build_metrics_row())

        # Middle section: Quick Launch + Side panels
        mid = QHBoxLayout()
        mid.setSpacing(16)

        left = QVBoxLayout()
        left.setSpacing(12)
        left.addWidget(_section_label("Quick Launch"))
        left.addWidget(self._build_quick_launch())
        mid.addLayout(left, 3)

        right = QVBoxLayout()
        right.setSpacing(12)
        right.addWidget(_section_label("Recent Activity"))
        right.addWidget(self._build_activity_panel())
        right.addWidget(_section_label("Notifications"))
        right.addWidget(self._build_notifications_panel())
        mid.addLayout(right, 2)

        root.addLayout(mid)

        # Footer
        root.addWidget(self._build_footer())

    def _build_header(self) -> QFrame:
        frame = QFrame()
        frame.setStyleSheet(f"""
            QFrame {{
                background: {COLOR_BG_PANEL};
                border: 1px solid {COLOR_BORDER};
                border-radius: 12px;
            }}
        """)
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(20, 14, 20, 14)

        icon_lbl = QLabel("⬡")
        icon_lbl.setStyleSheet(f"color: {COLOR_ACCENT_CYAN}; font-size: 28px;")

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        name_lbl = QLabel(APP_NAME)
        name_lbl.setStyleSheet(f"color: {COLOR_TEXT_PRIMARY}; font-size: 20px; font-weight: 700;")
        tag_lbl = QLabel(APP_TAGLINE)
        tag_lbl.setStyleSheet(f"color: {COLOR_TEXT_SECONDARY}; font-size: 11px;")
        title_col.addWidget(name_lbl)
        title_col.addWidget(tag_lbl)

        self.clock_lbl = QLabel()
        self.clock_lbl.setStyleSheet(f"color: {COLOR_ACCENT_CYAN}; font-size: 13px; font-weight: 600;")
        self.clock_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._update_clock()

        layout.addWidget(icon_lbl)
        layout.addSpacing(10)
        layout.addLayout(title_col)
        layout.addStretch()
        layout.addWidget(self.clock_lbl)
        return frame

    def _build_metrics_row(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(12)

        self.cpu_card = MetricCard("CPU", "percent")
        self.ram_card = MetricCard("RAM", "percent")
        self.disk_card = MetricCard("Disk", "percent")
        self.net_card = MetricCard("Network", "status")

        for card in (self.cpu_card, self.ram_card, self.disk_card, self.net_card):
            row.addWidget(card)
        return row

    def _build_quick_launch(self) -> QFrame:
        frame = QFrame()
        frame.setStyleSheet(CARD_STYLE)
        grid = QGridLayout(frame)
        grid.setContentsMargins(12, 12, 12, 12)
        grid.setSpacing(8)

        cols = 4
        for idx, dept in enumerate(DEPARTMENTS):
            btn = QPushButton(f"{dept['icon']}\n{dept['name']}")
            btn.setStyleSheet(LAUNCH_BTN_STYLE)
            btn.setFixedHeight(62)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            dept_id = dept["id"]
            btn.clicked.connect(lambda checked=False, d=dept_id: self.navigate_to.emit(d))
            grid.addWidget(btn, idx // cols, idx % cols)
        return frame

    def _build_activity_panel(self) -> QFrame:
        frame = QFrame()
        frame.setStyleSheet(CARD_STYLE)
        frame.setMinimumHeight(140)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(4)

        self.activity_labels: list[QLabel] = []
        for _ in range(8):
            lbl = QLabel("—")
            lbl.setStyleSheet(f"color: {COLOR_TEXT_SECONDARY}; font-size: 11px;")
            lbl.setWordWrap(False)
            layout.addWidget(lbl)
            self.activity_labels.append(lbl)
        layout.addStretch()
        self._refresh_activity()
        return frame

    def _build_notifications_panel(self) -> QFrame:
        frame = QFrame()
        frame.setStyleSheet(CARD_STYLE)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(4)

        self.notif_labels: list[QLabel] = []
        for _ in range(5):
            lbl = QLabel("—")
            lbl.setStyleSheet(f"color: {COLOR_TEXT_SECONDARY}; font-size: 11px;")
            lbl.setWordWrap(True)
            layout.addWidget(lbl)
            self.notif_labels.append(lbl)

        mark_btn = QPushButton("Mark All Read")
        mark_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                border: 1px solid {COLOR_BORDER};
                border-radius: 5px;
                color: {COLOR_TEXT_DIM};
                font-size: 10px;
                padding: 4px 8px;
            }}
            QPushButton:hover {{ color: {COLOR_ACCENT_CYAN}; border-color: {COLOR_ACCENT_CYAN}; }}
        """)
        mark_btn.clicked.connect(self._mark_notifications_read)
        layout.addWidget(mark_btn)
        layout.addStretch()
        self._refresh_notifications()
        return frame

    def _build_footer(self) -> QLabel:
        lbl = QLabel(f"{STUDIO_NAME}  •  v{APP_VERSION} Build {APP_BUILD}  •  Offline First")
        lbl.setStyleSheet(f"color: {COLOR_TEXT_DIM}; font-size: 10px;")
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        return lbl

    # ---------------------------------------------------------- Data refresh --

    def _setup_timer(self):
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.refresh)
        self._timer.start(2000)
        self.refresh()

        self._clock_timer = QTimer(self)
        self._clock_timer.timeout.connect(self._update_clock)
        self._clock_timer.start(1000)

    def _update_clock(self):
        self.clock_lbl.setText(datetime.now().strftime("%A, %d %b %Y  %H:%M:%S"))

    def refresh(self):
        """Refresh all system metrics and panels."""
        try:
            cpu = psutil.cpu_percent(interval=None)
            ram = psutil.virtual_memory()
            disk = psutil.disk_usage("/")

            self.cpu_card.set_value(f"{cpu:.0f}", "percent")
            self.ram_card.set_value(f"{ram.percent:.0f}", f"{ram.used // (1024**3):.1f} / {ram.total // (1024**3):.1f} GB")
            self.disk_card.set_value(f"{disk.percent:.0f}", f"{disk.used // (1024**3):.1f} / {disk.total // (1024**3):.1f} GB")

            # Color-code CPU card
            color = COLOR_SUCCESS if cpu < 60 else (COLOR_WARNING if cpu < 85 else COLOR_DANGER)
            self.cpu_card.value_lbl.setStyleSheet(f"color: {color}; font-size: 24px; font-weight: 700;")

            # Network status
            net = psutil.net_if_stats()
            up = any(s.isup for s in net.values())
            self.net_card.set_value("UP" if up else "DOWN", "interface status")
            net_color = COLOR_SUCCESS if up else COLOR_DANGER
            self.net_card.value_lbl.setStyleSheet(f"color: {net_color}; font-size: 24px; font-weight: 700;")
        except Exception:
            pass

        self._refresh_activity()
        self._refresh_notifications()

    def _refresh_activity(self):
        try:
            rows = db.get_recent_activity(8)
            for i, lbl in enumerate(self.activity_labels):
                if i < len(rows):
                    r = rows[i]
                    ts = str(r["created_at"])[:16]
                    lbl.setText(f"[{ts}] {r['department_id']}: {r['action']}")
                else:
                    lbl.setText("—")
        except Exception:
            pass

    def _refresh_notifications(self):
        try:
            rows = db.get_notifications(unread_only=False)
            for i, lbl in enumerate(self.notif_labels):
                if i < len(rows):
                    r = rows[i]
                    level = r["level"]
                    color = COLOR_SUCCESS if level == "info" else (COLOR_WARNING if level == "warning" else COLOR_DANGER)
                    lbl.setText(f"• {r['title']}: {r['message']}")
                    lbl.setStyleSheet(f"color: {color}; font-size: 11px;")
                else:
                    lbl.setText("—")
                    lbl.setStyleSheet(f"color: {COLOR_TEXT_DIM}; font-size: 11px;")
        except Exception:
            pass

    def _mark_notifications_read(self):
        try:
            db.mark_all_read()
            self._refresh_notifications()
        except Exception:
            pass
