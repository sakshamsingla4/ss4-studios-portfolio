"""
SS4 NEXUS - CLIPBOARD X Department
Clipboard history manager with search, pinning, categories and text transformations.
"""

import re
import sqlite3
from datetime import datetime

from PySide6.QtCore import Qt, QTimer, Signal, Slot
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication, QComboBox, QDialog, QDialogButtonBox,
    QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMessageBox, QPushButton, QTextEdit,
    QVBoxLayout, QWidget,
)

from src.core.constants import *
from src.core.database import db


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _is_possible_password(text: str) -> bool:
    """Heuristic: short text with uppercase + digits + symbols → possible password."""
    if len(text) >= 30:
        return False
    has_upper = bool(re.search(r"[A-Z]", text))
    has_digit = bool(re.search(r"\d", text))
    has_sym = bool(re.search(r"[!@#$%^&*()\-_=+\[\]{};:'\",.<>?/\\|`~]", text))
    return has_upper and has_digit and has_sym


CATEGORIES = ["All", "General", "Code", "URL", "Pinned", "Other"]


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------

def _ensure_table():
    db.execute(
        """CREATE TABLE IF NOT EXISTS clipboard_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content TEXT NOT NULL,
            category TEXT DEFAULT 'General',
            pinned INTEGER DEFAULT 0,
            created_at TEXT NOT NULL
        )"""
    )
    db.commit()


def _insert_entry(content: str, category: str = "General") -> int:
    cur = db.execute(
        "INSERT INTO clipboard_history (content, category, pinned, created_at) VALUES (?,?,0,?)",
        (content, category, datetime.now().isoformat(timespec="seconds")),
    )
    db.commit()
    return cur.lastrowid


def _fetch_entries(search: str = "", category: str = "All"):
    q = "SELECT id, content, category, pinned, created_at FROM clipboard_history"
    clauses, params = [], []
    if search:
        clauses.append("content LIKE ?")
        params.append(f"%{search}%")
    if category == "Pinned":
        clauses.append("pinned=1")
    elif category not in ("All", ""):
        clauses.append("category=?")
        params.append(category)
    if clauses:
        q += " WHERE " + " AND ".join(clauses)
    q += " ORDER BY pinned DESC, id DESC"
    return db.execute(q, params).fetchall()


def _toggle_pin(entry_id: int, pinned: int):
    db.execute("UPDATE clipboard_history SET pinned=? WHERE id=?", (1 - pinned, entry_id))
    db.commit()


def _delete_entry(entry_id: int):
    db.execute("DELETE FROM clipboard_history WHERE id=?", (entry_id,))
    db.commit()


def _clear_all():
    db.execute("DELETE FROM clipboard_history")
    db.commit()


# ---------------------------------------------------------------------------
# Entry detail dialog
# ---------------------------------------------------------------------------

class _EntryDialog(QDialog):
    def __init__(self, content: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Entry Detail")
        self.setMinimumSize(520, 320)
        self.setStyleSheet(f"background:{BG_PANEL}; color:{TEXT_PRIMARY};")
        layout = QVBoxLayout(self)

        self._text = QTextEdit(readOnly=False)
        self._text.setPlainText(content)
        self._text.setStyleSheet(
            f"background:{BG_CARD}; color:{TEXT_PRIMARY}; border:1px solid {BORDER};"
        )
        layout.addWidget(self._text)

        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

    def get_text(self) -> str:
        return self._text.toPlainText()


# ---------------------------------------------------------------------------
# Main Widget
# ---------------------------------------------------------------------------

class ClipboardXWidget(QWidget):
    """CLIPBOARD X — history manager with monitoring toggle."""

    def __init__(self, parent=None):
        super().__init__(parent)
        _ensure_table()
        self._monitoring = False
        self._last_text = ""
        self._entries: list = []  # list of rows

        self._build_ui()
        self._refresh_list()

        # Clipboard monitoring is OFF by default; connected on demand
        self._clipboard = QApplication.clipboard()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(10)

        # Header
        hdr = QHBoxLayout()
        title = QLabel("📋 CLIPBOARD X")
        title.setFont(QFont("Segoe UI", 15, QFont.Bold))
        title.setStyleSheet(f"color:{ACCENT_CYAN};")
        hdr.addWidget(title)
        hdr.addStretch()

        # Monitor toggle
        self._btn_monitor = QPushButton("▶ Enable Monitoring")
        self._btn_monitor.setCheckable(True)
        self._btn_monitor.setStyleSheet(self._btn_style(ACCENT_CYAN))
        self._btn_monitor.clicked.connect(self._toggle_monitoring)
        hdr.addWidget(self._btn_monitor)

        root.addLayout(hdr)

        # Warning
        warn = QLabel(
            "⚠  WARNING: Do NOT use this tool to store passwords or sensitive credentials. "
            "Use PASSWORD VAULT instead."
        )
        warn.setWordWrap(True)
        warn.setStyleSheet(
            f"color:{WARNING}; background:{BG_CARD}; border:1px solid {WARNING};"
            f" border-radius:4px; padding:6px;"
        )
        root.addWidget(warn)

        # Controls row
        ctrl = QHBoxLayout()

        self._search = QLineEdit(placeholderText="Search history…")
        self._search.setStyleSheet(self._input_style())
        self._search.textChanged.connect(self._refresh_list)
        ctrl.addWidget(self._search, 3)

        self._cat_combo = QComboBox()
        self._cat_combo.addItems(CATEGORIES)
        self._cat_combo.setStyleSheet(self._input_style())
        self._cat_combo.currentTextChanged.connect(self._refresh_list)
        ctrl.addWidget(self._cat_combo, 1)

        btn_clear = QPushButton("🗑 Clear All")
        btn_clear.setStyleSheet(self._btn_style(DANGER))
        btn_clear.clicked.connect(self._clear_all)
        ctrl.addWidget(btn_clear)

        root.addLayout(ctrl)

        # List
        self._list = QListWidget()
        self._list.setStyleSheet(
            f"QListWidget{{background:{BG_CARD}; color:{TEXT_PRIMARY}; border:1px solid {BORDER};}}"
            f"QListWidget::item:selected{{background:{ACCENT_CYAN}20; color:{ACCENT_CYAN};}}"
        )
        self._list.itemDoubleClicked.connect(self._view_entry)
        root.addWidget(self._list, 1)

        # Action buttons
        actions = QHBoxLayout()

        for label, slot in [
            ("📋 Copy", self._copy_selected),
            ("📌 Pin/Unpin", self._pin_selected),
            ("✏ Edit Category", self._edit_category),
            ("❌ Delete", self._delete_selected),
        ]:
            b = QPushButton(label)
            b.setStyleSheet(self._btn_style(ACCENT_CYAN))
            b.clicked.connect(slot)
            actions.addWidget(b)

        actions.addStretch()
        root.addLayout(actions)

        # Text transformations
        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet(f"color:{BORDER};")
        root.addWidget(sep)

        xform_lbl = QLabel("Text Transformations (applies to selected entry):")
        xform_lbl.setStyleSheet(f"color:{TEXT_SECONDARY};")
        root.addWidget(xform_lbl)

        xform_row = QHBoxLayout()
        for label, fn in [
            ("UPPER", lambda: self._transform("upper")),
            ("lower", lambda: self._transform("lower")),
            ("Title", lambda: self._transform("title")),
            ("Trim",  lambda: self._transform("trim")),
        ]:
            b = QPushButton(label)
            b.setStyleSheet(self._btn_style(TEXT_DIM))
            b.clicked.connect(fn)
            xform_row.addWidget(b)
        xform_row.addStretch()
        root.addLayout(xform_row)

        # Status bar
        self._status = QLabel("Monitoring: OFF")
        self._status.setStyleSheet(f"color:{TEXT_DIM}; font-size:11px;")
        root.addWidget(self._status)

    # ------------------------------------------------------------------
    # Monitoring
    # ------------------------------------------------------------------

    def _toggle_monitoring(self, checked: bool):
        self._monitoring = checked
        if checked:
            self._btn_monitor.setText("⏹ Disable Monitoring")
            self._clipboard.dataChanged.connect(self._on_clipboard_changed)
            self._status.setText(f"Monitoring: ON  |  {len(self._entries)} entries")
        else:
            self._btn_monitor.setText("▶ Enable Monitoring")
            try:
                self._clipboard.dataChanged.disconnect(self._on_clipboard_changed)
            except RuntimeError:
                pass
            self._status.setText("Monitoring: OFF")

    @Slot()
    def _on_clipboard_changed(self):
        mime = self._clipboard.mimeData()
        if not mime.hasText():
            return
        text = mime.text().strip()
        if not text or text == self._last_text:
            return
        self._last_text = text

        # Password heuristic
        if _is_possible_password(text):
            resp = QMessageBox.warning(
                self,
                "Possible Password Detected",
                "The copied text looks like a password.\n\n"
                "SS4 NEXUS will NOT force-store it, but are you sure you want to save it "
                "to Clipboard History? For passwords, use PASSWORD VAULT.",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if resp != QMessageBox.Yes:
                return

        _insert_entry(text)
        self._refresh_list()
        n = len(self._entries)
        self._status.setText(f"Monitoring: ON  |  {n} entries  |  Last captured: {datetime.now().strftime('%H:%M:%S')}")

    # ------------------------------------------------------------------
    # List management
    # ------------------------------------------------------------------

    def _refresh_list(self):
        search = self._search.text()
        cat = self._cat_combo.currentText()
        self._entries = _fetch_entries(search, cat)
        self._list.clear()
        for row in self._entries:
            eid, content, category, pinned, created_at = row
            pin_icon = "📌 " if pinned else ""
            preview = content[:80].replace("\n", " ")
            label = f"{pin_icon}[{category}]  {preview}"
            if len(content) > 80:
                label += "…"
            item = QListWidgetItem(label)
            item.setData(Qt.UserRole, eid)
            item.setData(Qt.UserRole + 1, content)
            item.setData(Qt.UserRole + 2, pinned)
            if pinned:
                item.setForeground(Qt.yellow)
            self._list.addItem(item)

    def _selected_item(self):
        items = self._list.selectedItems()
        if not items:
            QMessageBox.information(self, "No Selection", "Please select an entry first.")
            return None
        return items[0]

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def _copy_selected(self):
        item = self._selected_item()
        if item:
            self._clipboard.setText(item.data(Qt.UserRole + 1))
            self._status.setText("Copied to clipboard.")

    def _pin_selected(self):
        item = self._selected_item()
        if not item:
            return
        eid = item.data(Qt.UserRole)
        pinned = item.data(Qt.UserRole + 2)
        _toggle_pin(eid, pinned)
        self._refresh_list()

    def _delete_selected(self):
        item = self._selected_item()
        if not item:
            return
        eid = item.data(Qt.UserRole)
        if QMessageBox.question(self, "Delete Entry", "Delete this clipboard entry?",
                                QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            _delete_entry(eid)
            self._refresh_list()

    def _clear_all(self):
        if QMessageBox.question(
            self, "Clear History",
            "Delete ALL clipboard history entries? This cannot be undone.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        ) == QMessageBox.Yes:
            _clear_all()
            self._refresh_list()
            self._status.setText("All history cleared.")

    def _view_entry(self, item: QListWidgetItem):
        content = item.data(Qt.UserRole + 1)
        dlg = _EntryDialog(content, self)
        if dlg.exec() == QDialog.Accepted:
            new_text = dlg.get_text()
            eid = item.data(Qt.UserRole)
            db.execute("UPDATE clipboard_history SET content=? WHERE id=?", (new_text, eid))
            db.commit()
            self._refresh_list()

    def _edit_category(self):
        item = self._selected_item()
        if not item:
            return
        eid = item.data(Qt.UserRole)
        dlg = QDialog(self)
        dlg.setWindowTitle("Edit Category")
        dlg.setStyleSheet(f"background:{BG_PANEL}; color:{TEXT_PRIMARY};")
        lay = QVBoxLayout(dlg)
        combo = QComboBox()
        combo.addItems([c for c in CATEGORIES if c not in ("All", "Pinned")])
        lay.addWidget(QLabel("Select category:"))
        lay.addWidget(combo)
        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        lay.addWidget(btns)
        if dlg.exec() == QDialog.Accepted:
            db.execute("UPDATE clipboard_history SET category=? WHERE id=?",
                       (combo.currentText(), eid))
            db.commit()
            self._refresh_list()

    def _transform(self, mode: str):
        item = self._selected_item()
        if not item:
            return
        eid = item.data(Qt.UserRole)
        text = item.data(Qt.UserRole + 1)
        mapping = {
            "upper": text.upper(),
            "lower": text.lower(),
            "title": text.title(),
            "trim":  text.strip(),
        }
        new_text = mapping.get(mode, text)
        db.execute("UPDATE clipboard_history SET content=? WHERE id=?", (new_text, eid))
        db.commit()
        self._refresh_list()
        self._status.setText(f"Transformation '{mode}' applied.")

    # ------------------------------------------------------------------
    # Style helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _btn_style(color: str) -> str:
        return (
            f"QPushButton{{background:{BG_CARD}; color:{color}; border:1px solid {color};"
            f" border-radius:4px; padding:4px 10px; font-size:12px;}}"
            f"QPushButton:hover{{background:{color}22;}}"
            f"QPushButton:checked{{background:{color}33;}}"
        )

    @staticmethod
    def _input_style() -> str:
        return (
            f"QLineEdit, QComboBox{{background:{BG_CARD}; color:{TEXT_PRIMARY};"
            f" border:1px solid {BORDER}; border-radius:4px; padding:4px;}}"
        )

    def closeEvent(self, event):
        if self._monitoring:
            try:
                self._clipboard.dataChanged.disconnect(self._on_clipboard_changed)
            except RuntimeError:
                pass
        super().closeEvent(event)
