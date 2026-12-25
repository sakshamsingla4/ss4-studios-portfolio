"""
SS4 NEXUS - NEXUS SETTINGS Department
Central configuration: appearance themes, accent colors, startup prefs, privacy & backup.
"""

import os
import shutil

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QLabel,
    QPushButton, QComboBox, QCheckBox, QSlider, QMessageBox,
    QFileDialog, QFrame, QGridLayout
)

from src.core.constants import *
from src.core.database import db
from src.core.settings_manager import settings


class NexusSettingsWidget(QWidget):
    """NEXUS SETTINGS Department: Configuration & System Preferences."""

    accent_changed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        header = QHBoxLayout()
        title = QLabel("NEXUS SETTINGS")
        title.setStyleSheet(f"color: {ACCENT_CYAN}; font-size: 18px; font-weight: 700; letter-spacing: 1px;")
        desc = QLabel("Global preferences, design customization, database maintenance & privacy controls")
        desc.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px; margin-left: 8px;")
        header.addWidget(title)
        header.addWidget(desc)
        header.addStretch()
        layout.addLayout(header)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_appearance_tab(), "Appearance & Theme")
        self.tabs.addTab(self._build_system_tab(), "System Preferences")
        self.tabs.addTab(self._build_privacy_tab(), "Privacy & Data")
        self.tabs.addTab(self._build_about_tab(), "About SS4 NEXUS")
        layout.addWidget(self.tabs)

    # ── TAB 1: Appearance ────────────────────────────────────────────
    def _build_appearance_tab(self) -> QWidget:
        tab = QWidget()
        l = QVBoxLayout(tab)
        l.setSpacing(16)

        # Accent Color
        l.addWidget(QLabel("<b>Accent Color Palette:</b>"))
        color_grid = QHBoxLayout()
        accents = [
            ("Electric Cyan", COLOR_ACCENT_CYAN),
            ("Neon Blue", COLOR_ACCENT_BLUE),
            ("Cyber Purple", COLOR_ACCENT_PURPLE),
            ("Emerald Green", COLOR_SUCCESS),
            ("Amber Gold", COLOR_WARNING),
            ("Crimson Red", COLOR_DANGER),
        ]
        for name, col in accents:
            btn = QPushButton(name)
            btn.setStyleSheet(f"background-color: {col}22; color: {col}; border: 2px solid {col}; font-weight: bold; padding: 10px;")
            btn.clicked.connect(lambda checked, c=col: self._apply_accent(c))
            color_grid.addWidget(btn)
        l.addLayout(color_grid)

        # Animations & Motion
        l.addWidget(QLabel("<b>Motion & Visual Effects:</b>"))
        self.anim_check = QCheckBox("Enable UI Animations & Transition Fades")
        self.anim_check.setChecked(settings.get_bool("animations_enabled", True))
        self.anim_check.stateChanged.connect(lambda s: settings.set("animations_enabled", "true" if s else "false"))

        self.reduced_motion_check = QCheckBox("Reduced Motion Mode (Low-power rendering)")
        self.reduced_motion_check.setChecked(settings.get_bool("reduced_motion", False))
        self.reduced_motion_check.stateChanged.connect(lambda s: settings.set("reduced_motion", "true" if s else "false"))

        l.addWidget(self.anim_check)
        l.addWidget(self.reduced_motion_check)
        l.addStretch()
        return tab

    def _apply_accent(self, color: str):
        settings.set("accent_color", color)
        self.accent_changed.emit(color)
        QMessageBox.information(self, "Theme Applied", f"Accent color updated to {color}.")

    # ── TAB 2: System Preferences ────────────────────────────────────
    def _build_system_tab(self) -> QWidget:
        tab = QWidget()
        l = QVBoxLayout(tab)
        l.setSpacing(14)

        # Startup Department
        l.addWidget(QLabel("<b>Startup Department:</b>"))
        self.startup_combo = QComboBox()
        for d in DEPARTMENTS:
            self.startup_combo.addItem(f"{d['icon']}  {d['name']}", d["id"])
        current_startup = settings.get("startup_department", DEPT_NEXUS_CORE)
        idx = self.startup_combo.findData(current_startup)
        if idx >= 0:
            self.startup_combo.setCurrentIndex(idx)
        self.startup_combo.currentIndexChanged.connect(self._on_startup_dept_changed)
        l.addWidget(self.startup_combo)

        # Monitoring refresh rate
        l.addWidget(QLabel("<b>Hardware Monitor Polling Interval:</b>"))
        self.refresh_combo = QComboBox()
        self.refresh_combo.addItem("500 ms (High Performance / Gaming)", "500")
        self.refresh_combo.addItem("1000 ms (Standard Dynamic)", "1000")
        self.refresh_combo.addItem("2000 ms (Balanced Eco)", "2000")
        self.refresh_combo.addItem("5000 ms (Ultra Low Power)", "5000")
        curr_refresh = settings.get("monitoring_refresh_ms", "2000")
        idx_ref = self.refresh_combo.findData(curr_refresh)
        if idx_ref >= 0:
            self.refresh_combo.setCurrentIndex(idx_ref)
        self.refresh_combo.currentIndexChanged.connect(
            lambda: settings.set("monitoring_refresh_ms", self.refresh_combo.currentData())
        )
        l.addWidget(self.refresh_combo)

        # Notifications
        self.notif_check = QCheckBox("Enable Desktop Notifications within NEXUS")
        self.notif_check.setChecked(settings.get_bool("notifications_enabled", True))
        self.notif_check.stateChanged.connect(lambda s: settings.set("notifications_enabled", "true" if s else "false"))
        l.addWidget(self.notif_check)

        l.addStretch()
        return tab

    def _on_startup_dept_changed(self):
        dept_id = self.startup_combo.currentData()
        if dept_id:
            settings.set("startup_department", dept_id)

    # ── TAB 3: Privacy & Data ────────────────────────────────────────
    def _build_privacy_tab(self) -> QWidget:
        tab = QWidget()
        l = QVBoxLayout(tab)
        l.setSpacing(14)

        l.addWidget(QLabel("<b>Offline Privacy Guarantee:</b>"))
        p_text = QLabel(
            "• SS4 NEXUS operates 100% offline-first.\n"
            "• Zero cloud telemetry, zero analytics tracking, zero third-party SDKs.\n"
            "• All database records and encryption keys remain exclusively on your local machine."
        )
        p_text.setStyleSheet(f"color: {TEXT_SECONDARY}; line-height: 20px;")
        l.addWidget(p_text)

        l.addWidget(QLabel("<b>Local Database Management:</b>"))
        btn_backup = QPushButton("💾 Backup SQLite Database")
        btn_backup.setStyleSheet(f"background-color: {ACCENT_CYAN}22; color: {ACCENT_CYAN}; border: 1px solid {ACCENT_CYAN};")
        btn_backup.clicked.connect(self._backup_database)

        btn_clear_hist = QPushButton("Clear Activity History Log")
        btn_clear_hist.clicked.connect(self._clear_activity)

        btn_clear_clip = QPushButton("Clear Clipboard History Log")
        btn_clear_clip.clicked.connect(self._clear_clipboard)

        btn_reset = QPushButton("Reset All Settings to Defaults")
        btn_reset.setStyleSheet(f"border-color: {DANGER}; color: {DANGER};")
        btn_reset.clicked.connect(self._reset_defaults)

        l.addWidget(btn_backup)
        l.addWidget(btn_clear_hist)
        l.addWidget(btn_clear_clip)
        l.addWidget(btn_reset)
        l.addStretch()
        return tab

    def _backup_database(self):
        f, _ = QFileDialog.getSaveFileName(self, "Backup Database", "nexus_db_backup.db", "SQLite Database (*.db)")
        if f:
            try:
                db_path = db._db_path
                if db_path and os.path.exists(db_path):
                    shutil.copy2(db_path, f)
                    QMessageBox.information(self, "Backup Succeeded", f"Database backed up to:\n{f}")
            except Exception as e:
                QMessageBox.critical(self, "Backup Error", str(e))

    def _clear_activity(self):
        if QMessageBox.question(self, "Clear Activity", "Clear all recorded activity history?", QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            db.execute("DELETE FROM activity_history")
            QMessageBox.information(self, "Cleared", "Activity history cleared.")

    def _clear_clipboard(self):
        if QMessageBox.question(self, "Clear Clipboard", "Clear all saved clipboard history?", QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            db.execute("DELETE FROM clipboard_history")
            QMessageBox.information(self, "Cleared", "Clipboard history cleared.")

    def _reset_defaults(self):
        if QMessageBox.question(self, "Reset Settings", "Reset all preferences back to factory defaults?", QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            settings.reset_to_defaults()
            self._apply_accent(COLOR_ACCENT_CYAN)
            QMessageBox.information(self, "Reset", "Settings reset to defaults.")

    # ── TAB 4: About ─────────────────────────────────────────────────
    def _build_about_tab(self) -> QWidget:
        tab = QWidget()
        l = QVBoxLayout(tab)
        l.setAlignment(Qt.AlignCenter)

        logo = QLabel("⬡")
        logo.setStyleSheet(f"font-size: 56px; color: {ACCENT_CYAN};")
        logo.setAlignment(Qt.AlignCenter)
        l.addWidget(logo)

        name = QLabel(f"{APP_NAME}")
        name.setStyleSheet(f"font-size: 26px; font-weight: 700; color: {TEXT_PRIMARY}; letter-spacing: 2px;")
        name.setAlignment(Qt.AlignCenter)
        l.addWidget(name)

        tag = QLabel(APP_TAGLINE)
        tag.setStyleSheet(f"color: {ACCENT_CYAN}; font-size: 13px; font-weight: 600; margin-bottom: 8px;")
        tag.setAlignment(Qt.AlignCenter)
        l.addWidget(tag)

        info = QLabel(
            f"Version {APP_VERSION} (Build {APP_BUILD})\n"
            f"Created by {STUDIO_NAME}\n\n"
            "Philosophy: Free Forever. Offline First. Built to Expand.\n"
            "Platform: Windows 10 / Windows 11\n"
            "Tech Stack: Python, PySide6, SQLite, psutil, cryptography, Pillow, qrcode, pypdf"
        )
        info.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px; line-height: 20px;")
        info.setAlignment(Qt.AlignCenter)
        l.addWidget(info)
        l.addStretch()
        return tab
