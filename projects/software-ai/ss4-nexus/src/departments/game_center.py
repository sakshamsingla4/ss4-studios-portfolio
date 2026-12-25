"""
SS4 NEXUS - GAME CENTER Department
Game library and launcher: manual game registry, session tracking, category management.
"""

import os
import subprocess
from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QLabel,
    QPushButton, QLineEdit, QListWidget, QListWidgetItem,
    QMessageBox, QComboBox, QSplitter, QTextEdit, QFileDialog,
    QTableWidget, QTableWidgetItem, QHeaderView
)

from src.core.constants import *
from src.core.database import db


class GameCenterWidget(QWidget):
    """GAME CENTER Department: Offline Game Library & Launcher."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_game_id = None
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        header = QHBoxLayout()
        title = QLabel("GAME CENTER")
        title.setStyleSheet(f"color: {ACCENT_CYAN}; font-size: 18px; font-weight: 700; letter-spacing: 1px;")
        desc = QLabel("Personal offline game launcher, manual title catalog, playtime tracker & notes")
        desc.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px; margin-left: 8px;")
        header.addWidget(title)
        header.addWidget(desc)
        header.addStretch()
        layout.addLayout(header)

        # Disclaimer
        disc = QLabel("🎮 Note: SS4 NEXUS launches user-owned local executables without telemetry or DRM modification.")
        disc.setStyleSheet(f"color: {TEXT_DIM}; font-size: 11px;")
        layout.addWidget(disc)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_library_tab(), "Game Library")
        self.tabs.addTab(self._build_manage_tab(), "Register / Edit Game")
        layout.addWidget(self.tabs)

    # ── TAB 1: Library ───────────────────────────────────────────────
    def _build_library_tab(self) -> QWidget:
        tab = QWidget()
        l = QVBoxLayout(tab)

        bar = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search games by name or genre...")
        self.search_input.textChanged.connect(self._load_games)

        btn_launch = QPushButton("▶ Launch Game")
        btn_launch.setStyleSheet(f"background-color: {SUCCESS}22; color: {SUCCESS}; border: 1px solid {SUCCESS}; font-weight: bold; padding: 6px 14px;")
        btn_launch.clicked.connect(self._launch_selected_game)

        btn_del = QPushButton("Remove from Library")
        btn_del.setStyleSheet(f"border-color: {DANGER}; color: {DANGER};")
        btn_del.clicked.connect(self._delete_game)

        bar.addWidget(self.search_input, 1)
        bar.addWidget(btn_launch)
        bar.addWidget(btn_del)
        l.addLayout(bar)

        self.games_table = QTableWidget(0, 5)
        self.games_table.setHorizontalHeaderLabels(["Game Title", "Category / Genre", "Play Count", "Last Played", "Executable Path"])
        self.games_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.Stretch)
        self.games_table.doubleClicked.connect(self._launch_selected_game)
        l.addWidget(self.games_table)

        self._load_games()
        return tab

    def _load_games(self):
        self.games_table.setRowCount(0)
        query = self.search_input.text().strip().lower()
        rows = db.fetchall("SELECT id, name, category, play_count, last_played, path FROM games ORDER BY id DESC")
        row_idx = 0
        for r in rows:
            if not query or query in r["name"].lower() or query in (r["category"] or "").lower():
                self.games_table.insertRow(row_idx)
                item_title = QTableWidgetItem(f"🎮 {r['name']}")
                item_title.setData(Qt.UserRole, r["id"])
                self.games_table.setItem(row_idx, 0, item_title)
                self.games_table.setItem(row_idx, 1, QTableWidgetItem(r["category"] or "General"))
                self.games_table.setItem(row_idx, 2, QTableWidgetItem(str(r["play_count"])))
                self.games_table.setItem(row_idx, 3, QTableWidgetItem(r["last_played"] or "Never"))
                self.games_table.setItem(row_idx, 4, QTableWidgetItem(r["path"] or ""))
                row_idx += 1

    def _launch_selected_game(self):
        curr = self.games_table.currentRow()
        if curr < 0:
            QMessageBox.information(self, "Select Game", "Please select a game from the library table.")
            return

        gid = self.games_table.item(curr, 0).data(Qt.UserRole)
        row = db.fetchone("SELECT * FROM games WHERE id=?", (gid,))
        if not row or not row["path"] or not os.path.exists(row["path"]):
            QMessageBox.warning(self, "File Not Found", f"Executable not found at:\n{row['path'] if row else ''}")
            return

        try:
            subprocess.Popen(row["path"], cwd=os.path.dirname(row["path"]))
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            db.execute("UPDATE games SET play_count=play_count+1, last_played=? WHERE id=?", (now_str, gid))
            db.log_activity("game_center", "launch_game", row["name"])
            self._load_games()
        except Exception as e:
            QMessageBox.critical(self, "Launch Error", str(e))

    def _delete_game(self):
        curr = self.games_table.currentRow()
        if curr < 0:
            return
        gid = self.games_table.item(curr, 0).data(Qt.UserRole)
        title = self.games_table.item(curr, 0).text()
        confirm = QMessageBox.question(
            self, "Remove Game",
            f"Remove '{title}' from SS4 NEXUS library?\n\n(This will NOT delete your game files on disk.)",
            QMessageBox.Yes | QMessageBox.No
        )
        if confirm == QMessageBox.Yes:
            db.execute("DELETE FROM games WHERE id=?", (gid,))
            self._load_games()

    # ── TAB 2: Register / Edit ───────────────────────────────────────
    def _build_manage_tab(self) -> QWidget:
        tab = QWidget()
        l = QVBoxLayout(tab)

        bar1 = QHBoxLayout()
        self.game_name_in = QLineEdit()
        self.game_name_in.setPlaceholderText("Game Title...")
        self.game_cat_in = QComboBox()
        self.game_cat_in.setEditable(True)
        self.game_cat_in.addItems(["Action", "RPG", "Strategy", "Indie", "Simulation", "Retro", "General"])
        bar1.addWidget(QLabel("Title:"))
        bar1.addWidget(self.game_name_in, 1)
        bar1.addWidget(QLabel("Category:"))
        bar1.addWidget(self.game_cat_in)
        l.addLayout(bar1)

        bar2 = QHBoxLayout()
        self.game_path_in = QLineEdit()
        self.game_path_in.setPlaceholderText("Path to game executable (.exe)...")
        btn_browse = QPushButton("Browse Executable...")
        btn_browse.clicked.connect(self._browse_game_exe)
        bar2.addWidget(QLabel("Executable:"))
        bar2.addWidget(self.game_path_in, 1)
        bar2.addWidget(btn_browse)
        l.addLayout(bar2)

        l.addWidget(QLabel("Game Notes / Strategy Cheatsheet:"))
        self.game_notes_in = QTextEdit()
        self.game_notes_in.setPlaceholderText("Keep your strategy notes, walkthrough bookmarks, or keybind reminders here...")
        l.addWidget(self.game_notes_in)

        btn_save = QPushButton("Save Game to Library")
        btn_save.setStyleSheet(f"background-color: {ACCENT_CYAN}22; color: {ACCENT_CYAN}; border: 1px solid {ACCENT_CYAN}; font-weight: bold; padding: 8px;")
        btn_save.clicked.connect(self._save_game)
        l.addWidget(btn_save)
        return tab

    def _browse_game_exe(self):
        f, _ = QFileDialog.getOpenFileName(self, "Select Game Executable", "", "Executables (*.exe *.bat *.cmd);;All Files (*)")
        if f:
            self.game_path_in.setText(f)
            if not self.game_name_in.text():
                stem = os.path.splitext(os.path.basename(f))[0]
                self.game_name_in.setText(stem.replace("_", " ").title())

    def _save_game(self):
        name = self.game_name_in.text().strip()
        path = self.game_path_in.text().strip()
        cat = self.game_cat_in.currentText().strip() or "General"
        notes = self.game_notes_in.toPlainText()

        if not name or not path:
            QMessageBox.warning(self, "Missing Information", "Both Title and Executable Path are required.")
            return

        db.execute("INSERT INTO games (name, path, category, notes) VALUES (?, ?, ?, ?)", (name, path, cat, notes))
        db.log_activity("game_center", "register_game", name)
        QMessageBox.information(self, "Game Registered", f"'{name}' added to your library.")

        self.game_name_in.clear()
        self.game_path_in.clear()
        self.game_notes_in.clear()
        self._load_games()
        self.tabs.setCurrentIndex(0)
