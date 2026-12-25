"""
SS4 NEXUS - Main Application Window
The primary window containing sidebar, topbar, and content area.
"""

import sys
import os
import logging
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QStackedWidget, QLabel, QMessageBox, QDialog,
    QVBoxLayout as QVBox, QPushButton, QListWidget,
    QListWidgetItem, QApplication, QFrame
)
from PySide6.QtCore import Qt, QTimer, QSize, Signal, QThread
from PySide6.QtGui import QFont, QIcon, QColor

from src.core.constants import *
from src.core.database import db
from src.core.settings_manager import settings
from src.ui.components.sidebar import Sidebar
from src.ui.components.topbar import TopBar

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """SS4 NEXUS main application window."""

    def __init__(self):
        super().__init__()
        self._dept_widgets = {}
        self._setup_window()
        self._setup_ui()
        self._load_departments()
        self._connect_signals()
        self._navigate_to_startup()
        logger.info("MainWindow initialized.")

    def _setup_window(self):
        self.setWindowTitle(f"{APP_NAME} — {APP_TAGLINE}")
        self.setMinimumSize(1100, 680)
        self.resize(1400, 860)
        self._center_window()

    def _center_window(self):
        screen = QApplication.primaryScreen().geometry()
        self.move(
            (screen.width() - self.width()) // 2,
            (screen.height() - self.height()) // 2
        )

    def _setup_ui(self):
        # Central widget
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Top bar
        self._topbar = TopBar()
        main_layout.addWidget(self._topbar)

        # Content area (sidebar + pages)
        content = QHBoxLayout()
        content.setContentsMargins(0, 0, 0, 0)
        content.setSpacing(0)

        # Sidebar
        self._sidebar = Sidebar()
        content.addWidget(self._sidebar)

        # Page stack
        self._stack = QStackedWidget()
        self._stack.setStyleSheet(f"background-color: {COLOR_BG_DEEP};")
        content.addWidget(self._stack, 1)

        main_layout.addLayout(content, 1)

        # Status bar
        self.statusBar().showMessage(f"  {APP_NAME} v{APP_VERSION}  |  {STUDIO_NAME}  |  {APP_TAGLINE}")
        self.statusBar().setStyleSheet(f"""
            QStatusBar {{
                background-color: {COLOR_BG_PANEL};
                color: {COLOR_TEXT_DIM};
                border-top: 1px solid {COLOR_BORDER};
                font-size: 11px;
            }}
        """)

    def _load_departments(self):
        """Lazy-load all 20 department widgets."""
        self._placeholder_pages = {}

        for dept in DEPARTMENTS:
            dept_id = dept["id"]
            widget = self._create_placeholder(dept)
            self._dept_widgets[dept_id] = widget
            self._stack.addWidget(widget)

    def _create_placeholder(self, dept: dict) -> QWidget:
        """Create a styled placeholder page, replaced by real widget on first visit."""
        w = QWidget()
        w.setProperty("dept_id", dept["id"])
        layout = QVBoxLayout(w)
        layout.setAlignment(Qt.AlignCenter)

        icon_label = QLabel(dept["icon"])
        icon_label.setStyleSheet(f"font-size: 64px; color: {COLOR_ACCENT_CYAN};")
        icon_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(icon_label)

        name_label = QLabel(dept["name"])
        name_label.setStyleSheet(f"""
            font-size: 28px;
            font-weight: 700;
            color: {COLOR_TEXT_PRIMARY};
            letter-spacing: 3px;
        """)
        name_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(name_label)

        desc_label = QLabel(dept["desc"])
        desc_label.setStyleSheet(f"font-size: 14px; color: {COLOR_TEXT_SECONDARY};")
        desc_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(desc_label)

        loading_label = QLabel("Loading department...")
        loading_label.setStyleSheet(f"font-size: 12px; color: {COLOR_TEXT_DIM}; margin-top: 16px;")
        loading_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(loading_label)

        return w

    def _load_real_widget(self, dept_id: str):
        """Load the actual department widget, replacing the placeholder."""
        try:
            widget = self._import_dept(dept_id)
            if widget is None:
                return
            # Remove placeholder
            old = self._dept_widgets.get(dept_id)
            if old:
                idx = self._stack.indexOf(old)
                self._stack.removeWidget(old)
                old.deleteLater()
                self._stack.insertWidget(idx, widget)
                self._dept_widgets[dept_id] = widget
                self._stack.setCurrentWidget(widget)
        except Exception as e:
            logger.error(f"Failed to load department {dept_id}: {e}", exc_info=True)
            self.statusBar().showMessage(f"  Error loading {dept_id}: {e}", 5000)

    def _import_dept(self, dept_id: str):
        """Dynamically import and instantiate the department widget."""
        import importlib
        module_map = {
            DEPT_NEXUS_CORE:     ("src.departments.nexus_core",    "NexusCoreWidget"),
            DEPT_PULSE:          ("src.departments.pulse",         "PulseWidget"),
            DEPT_SENTINEL:       ("src.departments.sentinel",      "SentinelWidget"),
            DEPT_DEVFORGE:       ("src.departments.devforge",      "DevForgeWidget"),
            DEPT_FILE_COMMAND:   ("src.departments.file_command",  "FileCommandWidget"),
            DEPT_SPACEVISION:    ("src.departments.spacevision",   "SpaceVisionWidget"),
            DEPT_ARCHIVE:        ("src.departments.archive",       "ArchiveWidget"),
            DEPT_AUTOMATA:       ("src.departments.automata",      "AutomataWidget"),
            DEPT_FLOW:           ("src.departments.flow",          "FlowWidget"),
            DEPT_NETWATCH:       ("src.departments.netwatch",      "NetWatchWidget"),
            DEPT_CLIPBOARD_X:    ("src.departments.clipboard_x",   "ClipboardXWidget"),
            DEPT_SCREENLAB:      ("src.departments.screenlab",     "ScreenLabWidget"),
            DEPT_MEDIA_HUB:      ("src.departments.media_hub",     "MediaHubWidget"),
            DEPT_PDF_STUDIO:     ("src.departments.pdf_studio",    "PDFStudioWidget"),
            DEPT_TEXT_LAB:       ("src.departments.text_lab",      "TextLabWidget"),
            DEPT_SYSTEM_CARE:    ("src.departments.system_care",   "SystemCareWidget"),
            DEPT_PASSWORD_VAULT: ("src.departments.password_vault","PasswordVaultWidget"),
            DEPT_DATA_LAB:       ("src.departments.data_lab",      "DataLabWidget"),
            DEPT_GAME_CENTER:    ("src.departments.game_center",   "GameCenterWidget"),
            DEPT_SETTINGS:       ("src.departments.nexus_settings","NexusSettingsWidget"),
        }
        if dept_id not in module_map:
            return None

        mod_path, class_name = module_map[dept_id]
        try:
            mod = importlib.import_module(mod_path)
            cls = getattr(mod, class_name)
            widget = cls()

            # Connect navigate_to signal if present
            if hasattr(widget, "navigate_to"):
                widget.navigate_to.connect(self._navigate_to)

            # Connect accent_changed if present (settings page)
            if hasattr(widget, "accent_changed"):
                widget.accent_changed.connect(self._on_accent_changed)

            return widget
        except ModuleNotFoundError as e:
            logger.warning(f"Department module not found: {mod_path} — {e}")
            return self._create_coming_soon(dept_id, str(e))
        except Exception as e:
            logger.error(f"Error instantiating {class_name}: {e}", exc_info=True)
            return self._create_error_page(dept_id, str(e))

    def _create_coming_soon(self, dept_id: str, detail: str = "") -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setAlignment(Qt.AlignCenter)
        dept = next((d for d in DEPARTMENTS if d["id"] == dept_id), None)
        icon = dept["icon"] if dept else "🚧"
        name = dept["name"] if dept else dept_id.upper()
        lbl = QLabel(f"{icon}")
        lbl.setStyleSheet(f"font-size: 48px; color: {COLOR_ACCENT_CYAN};")
        lbl.setAlignment(Qt.AlignCenter)
        layout.addWidget(lbl)
        t = QLabel(f"{name}")
        t.setStyleSheet(f"font-size: 22px; font-weight: 700; color: {COLOR_TEXT_PRIMARY}; letter-spacing: 2px;")
        t.setAlignment(Qt.AlignCenter)
        layout.addWidget(t)
        s = QLabel("Department coming soon in the next phase.")
        s.setStyleSheet(f"color: {COLOR_TEXT_SECONDARY}; font-size: 13px;")
        s.setAlignment(Qt.AlignCenter)
        layout.addWidget(s)
        if detail:
            d = QLabel(f"<small>{detail}</small>")
            d.setStyleSheet(f"color: {COLOR_TEXT_DIM}; font-size: 10px; margin-top: 8px;")
            d.setAlignment(Qt.AlignCenter)
            layout.addWidget(d)
        return w

    def _create_error_page(self, dept_id: str, detail: str = "") -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setAlignment(Qt.AlignCenter)
        lbl = QLabel("⚠")
        lbl.setStyleSheet(f"font-size: 48px; color: {COLOR_WARNING};")
        lbl.setAlignment(Qt.AlignCenter)
        layout.addWidget(lbl)
        t = QLabel("Error Loading Department")
        t.setStyleSheet(f"font-size: 20px; font-weight: 700; color: {COLOR_WARNING};")
        t.setAlignment(Qt.AlignCenter)
        layout.addWidget(t)
        d = QLabel(detail)
        d.setStyleSheet(f"color: {COLOR_TEXT_SECONDARY}; font-size: 11px; margin-top: 8px;")
        d.setAlignment(Qt.AlignCenter)
        d.setWordWrap(True)
        layout.addWidget(d)
        return w

    def _connect_signals(self):
        self._sidebar.department_selected.connect(self._navigate_to)
        self._topbar.settings_requested.connect(lambda: self._navigate_to(DEPT_SETTINGS))
        self._topbar.notifications_requested.connect(self._show_notifications)
        self._topbar.search_requested.connect(self._handle_global_search)

    def _navigate_to(self, dept_id: str):
        """Navigate to a department, loading it if not yet loaded."""
        # Find the dept info
        dept = next((d for d in DEPARTMENTS if d["id"] == dept_id), None)
        if dept is None:
            return

        self._topbar.set_title(dept["name"])
        self._sidebar.navigate_to(dept_id)

        current = self._dept_widgets.get(dept_id)
        if current and current.property("dept_id") == dept_id:
            # Still a placeholder - load the real widget
            self._load_real_widget(dept_id)
        else:
            # Already loaded - just switch
            w = self._dept_widgets.get(dept_id)
            if w:
                self._stack.setCurrentWidget(w)

        # Log activity
        db.log_activity(dept_id, "navigate", f"Opened {dept['name']}")

    def _navigate_to_startup(self):
        startup = settings.get("startup_department", DEPT_NEXUS_CORE)
        self._navigate_to(startup)

    def _show_notifications(self):
        notes = db.get_notifications(unread_only=False)
        dlg = QDialog(self)
        dlg.setWindowTitle("Notifications")
        dlg.setMinimumWidth(400)
        dlg.setStyleSheet(f"""
            QDialog {{
                background-color: {COLOR_BG_PANEL};
            }}
            QLabel {{ color: {COLOR_TEXT_PRIMARY}; }}
        """)
        layout = QVBoxLayout(dlg)
        layout.addWidget(QLabel(f"<b>Notifications</b>  ({len(notes)} total)"))
        lst = QListWidget()
        lst.setStyleSheet(f"background: {COLOR_BG_CARD}; border: 1px solid {COLOR_BORDER}; color: {COLOR_TEXT_PRIMARY};")
        for n in notes[:20]:
            item = QListWidgetItem(f"[{n['level'].upper()}] {n['title']} — {n['message']}")
            lst.addItem(item)
        if not notes:
            lst.addItem("No notifications.")
        layout.addWidget(lst)
        btn_close = QPushButton("Close")
        btn_close.clicked.connect(dlg.accept)
        layout.addWidget(btn_close)
        db.mark_all_read()
        self._topbar.set_notification_badge(0)
        dlg.exec()

    def _handle_global_search(self, query: str):
        if not query.strip():
            return
        # Simple: find matching departments and navigate
        query_lower = query.lower()
        for dept in DEPARTMENTS:
            if query_lower in dept["name"].lower() or query_lower in dept["desc"].lower():
                self._navigate_to(dept["id"])
                self.statusBar().showMessage(f"  Search: navigated to {dept['name']}", 3000)
                return
        self.statusBar().showMessage(f"  No department matched: {query}", 3000)

    def _on_accent_changed(self, color: str):
        """Re-apply stylesheet with new accent color."""
        from src.ui.theme import get_main_stylesheet
        self.setStyleSheet(get_main_stylesheet(color))
        settings.set("accent_color", color)

    def closeEvent(self, event):
        logger.info("Application closing.")
        db.close()
        event.accept()
