"""
SS4 NEXUS - Sidebar Navigation Component
Expandable futuristic sidebar with 20 departments.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QScrollArea, QFrame, QSizePolicy, QLineEdit
)
from PySide6.QtCore import Qt, QPropertyAnimation, QEasingCurve, Signal, QSize
from PySide6.QtGui import QFont, QColor, QPainter, QLinearGradient, QBrush

from src.core.constants import *


class NavButton(QPushButton):
    """Single navigation button."""

    def __init__(self, dept: dict, collapsed: bool = False):
        super().__init__()
        self.dept = dept
        self.collapsed = collapsed
        self.setObjectName("NavBtn")
        self.setProperty("active", "false")
        self.setMinimumHeight(44)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(dept["desc"])
        self._update_text()

    def _update_text(self):
        if self.collapsed:
            self.setText(self.dept["icon"])
            self.setToolTip(f"{self.dept['name']}\n{self.dept['desc']}")
        else:
            self.setText(f" {self.dept['icon']}  {self.dept['name']}")

    def set_collapsed(self, collapsed: bool):
        self.collapsed = collapsed
        self._update_text()

    def set_active(self, active: bool):
        self.setProperty("active", "true" if active else "false")
        self.style().unpolish(self)
        self.style().polish(self)


class Sidebar(QWidget):
    """Expandable left sidebar navigation."""

    department_selected = Signal(str)

    EXPANDED_WIDTH = 220
    COLLAPSED_WIDTH = 60

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self._collapsed = False
        self._nav_buttons: dict[str, NavButton] = {}
        self._active_id = DEPT_NEXUS_CORE
        self._setup_ui()
        self._apply_style()

    def _setup_ui(self):
        self.setFixedWidth(self.EXPANDED_WIDTH)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 12, 8, 12)
        layout.setSpacing(2)

        # Header: logo + collapse button
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)

        self._logo_label = QLabel("⬡  NEXUS")
        self._logo_label.setStyleSheet(f"""
            color: {COLOR_ACCENT_CYAN};
            font-size: 15px;
            font-weight: 700;
            letter-spacing: 2px;
            padding: 4px 6px;
        """)
        header.addWidget(self._logo_label)
        header.addStretch()

        self._collapse_btn = QPushButton("◀")
        self._collapse_btn.setObjectName("NavBtn")
        self._collapse_btn.setFixedSize(30, 30)
        self._collapse_btn.setCursor(Qt.PointingHandCursor)
        self._collapse_btn.setToolTip("Toggle Sidebar")
        self._collapse_btn.clicked.connect(self.toggle_collapsed)
        header.addWidget(self._collapse_btn)

        layout.addLayout(header)

        # Search (shown when expanded)
        self._search_box = QLineEdit()
        self._search_box.setPlaceholderText("🔍  Search...")
        self._search_box.textChanged.connect(self._filter_nav)
        layout.addWidget(self._search_box)

        # Divider
        div = QFrame()
        div.setFrameShape(QFrame.HLine)
        div.setStyleSheet(f"color: {COLOR_BORDER}; margin: 4px 0;")
        layout.addWidget(div)

        # Scrollable nav area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        nav_container = QWidget()
        nav_container.setStyleSheet("background: transparent;")
        self._nav_layout = QVBoxLayout(nav_container)
        self._nav_layout.setContentsMargins(0, 0, 0, 0)
        self._nav_layout.setSpacing(2)

        for dept in DEPARTMENTS:
            btn = NavButton(dept, self._collapsed)
            btn.clicked.connect(lambda checked, d=dept["id"]: self._on_nav_click(d))
            self._nav_buttons[dept["id"]] = btn
            self._nav_layout.addWidget(btn)

        self._nav_layout.addStretch()
        scroll.setWidget(nav_container)
        layout.addWidget(scroll, 1)

        # Version footer
        self._version_label = QLabel(f"v{APP_VERSION}")
        self._version_label.setStyleSheet(f"color: {COLOR_TEXT_DIM}; font-size: 10px; padding: 4px;")
        self._version_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self._version_label)

        # Set initial active
        self._nav_buttons[self._active_id].set_active(True)

    def _apply_style(self):
        self.setStyleSheet(f"""
            QWidget#Sidebar {{
                background-color: {COLOR_BG_PANEL};
                border-right: 1px solid {COLOR_BORDER};
            }}
            QPushButton#NavBtn {{
                background-color: transparent;
                color: {COLOR_TEXT_SECONDARY};
                border: none;
                border-radius: 8px;
                padding: 10px 10px;
                text-align: left;
                font-size: 13px;
            }}
            QPushButton#NavBtn:hover {{
                background-color: {COLOR_ACCENT_CYAN}18;
                color: {COLOR_TEXT_PRIMARY};
            }}
            QPushButton#NavBtn[active="true"] {{
                background-color: {COLOR_ACCENT_CYAN}28;
                color: {COLOR_ACCENT_CYAN};
                border-left: 3px solid {COLOR_ACCENT_CYAN};
                font-weight: 600;
            }}
        """)

    def _on_nav_click(self, dept_id: str):
        if dept_id == self._active_id:
            return
        # Deactivate old
        if self._active_id in self._nav_buttons:
            self._nav_buttons[self._active_id].set_active(False)
        # Activate new
        self._active_id = dept_id
        self._nav_buttons[dept_id].set_active(True)
        self.department_selected.emit(dept_id)

    def _filter_nav(self, text: str):
        text = text.lower()
        for dept_id, btn in self._nav_buttons.items():
            dept_name = btn.dept["name"].lower()
            dept_desc = btn.dept["desc"].lower()
            match = text == "" or text in dept_name or text in dept_desc
            btn.setVisible(match)

    def toggle_collapsed(self):
        self._collapsed = not self._collapsed
        self._collapse_btn.setText("▶" if self._collapsed else "◀")

        # Animate width
        anim = QPropertyAnimation(self, b"minimumWidth")
        anim.setDuration(200)
        anim.setEasingCurve(QEasingCurve.OutCubic)
        anim.setStartValue(self.width())
        target = self.COLLAPSED_WIDTH if self._collapsed else self.EXPANDED_WIDTH
        anim.setEndValue(target)
        anim.start()

        # Also animate maximumWidth to constrain layout
        anim2 = QPropertyAnimation(self, b"maximumWidth")
        anim2.setDuration(200)
        anim2.setEasingCurve(QEasingCurve.OutCubic)
        anim2.setStartValue(self.width())
        anim2.setEndValue(target)
        anim2.start()

        # Update all buttons
        for btn in self._nav_buttons.values():
            btn.set_collapsed(self._collapsed)

        # Hide/show search and logo text
        self._search_box.setVisible(not self._collapsed)
        self._logo_label.setText("⬡" if self._collapsed else "⬡  NEXUS")
        self._version_label.setVisible(not self._collapsed)

    def navigate_to(self, dept_id: str):
        """Programmatically navigate."""
        if dept_id in self._nav_buttons:
            self._on_nav_click(dept_id)

    def get_active(self) -> str:
        return self._active_id
