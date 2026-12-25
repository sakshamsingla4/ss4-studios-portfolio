"""
SS4 NEXUS - ARCHIVE Department
Knowledge and information management: notes, bookmarks, and code snippets.
"""

import os
import webbrowser

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QLabel,
    QPushButton, QLineEdit, QTextEdit, QListWidget, QListWidgetItem,
    QMessageBox, QComboBox, QCheckBox, QSplitter, QInputDialog, QFileDialog
)

from src.core.constants import *
from src.core.database import db


class ArchiveWidget(QWidget):
    """ARCHIVE Department: Personal Knowledge & Information Management."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_note_id = None
        self._current_snippet_id = None
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        header = QHBoxLayout()
        title = QLabel("ARCHIVE")
        title.setStyleSheet(f"color: {ACCENT_CYAN}; font-size: 18px; font-weight: 700; letter-spacing: 1px;")
        desc = QLabel("Offline encrypted knowledge base: notes, bookmarks, code vault & snippets")
        desc.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px; margin-left: 8px;")
        header.addWidget(title)
        header.addWidget(desc)
        header.addStretch()
        layout.addLayout(header)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_notes_tab(), "Notes")
        self.tabs.addTab(self._build_bookmarks_tab(), "Bookmarks")
        self.tabs.addTab(self._build_snippets_tab(), "Code Snippets")
        layout.addWidget(self.tabs)

    # ── TAB 1: Notes ─────────────────────────────────────────────────
    def _build_notes_tab(self) -> QWidget:
        tab = QWidget()
        layout = QHBoxLayout(tab)

        # Left: list and controls
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)

        search_bar = QHBoxLayout()
        self.notes_search = QLineEdit()
        self.notes_search.setPlaceholderText("Search notes...")
        self.notes_search.textChanged.connect(self._load_notes)
        btn_new_note = QPushButton("+ New Note")
        btn_new_note.setStyleSheet(f"background-color: {ACCENT_CYAN}22; color: {ACCENT_CYAN}; border: 1px solid {ACCENT_CYAN};")
        btn_new_note.clicked.connect(self._create_new_note)

        search_bar.addWidget(self.notes_search)
        search_bar.addWidget(btn_new_note)
        left_layout.addLayout(search_bar)

        self.notes_list = QListWidget()
        self.notes_list.itemClicked.connect(self._on_note_selected)
        left_layout.addWidget(self.notes_list)

        btn_row = QHBoxLayout()
        btn_del_note = QPushButton("Delete Note")
        btn_del_note.setStyleSheet(f"border-color: {DANGER}; color: {DANGER};")
        btn_del_note.clicked.connect(self._delete_current_note)
        btn_export = QPushButton("Export All")
        btn_export.clicked.connect(self._export_notes)
        btn_row.addWidget(btn_export)
        btn_row.addStretch()
        btn_row.addWidget(btn_del_note)
        left_layout.addLayout(btn_row)

        # Right: editor
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)

        meta_bar = QHBoxLayout()
        self.note_title_input = QLineEdit()
        self.note_title_input.setPlaceholderText("Note Title...")
        self.note_cat_input = QComboBox()
        self.note_cat_input.setEditable(True)
        self.note_cat_input.addItems(["General", "Ideas", "Project", "Personal", "Research"])

        btn_save = QPushButton("Save Note")
        btn_save.setStyleSheet(f"background-color: {ACCENT_CYAN}22; color: {ACCENT_CYAN}; border: 1px solid {ACCENT_CYAN};")
        btn_save.clicked.connect(self._save_current_note)

        meta_bar.addWidget(QLabel("Title:"))
        meta_bar.addWidget(self.note_title_input, 1)
        meta_bar.addWidget(QLabel("Category:"))
        meta_bar.addWidget(self.note_cat_input)
        meta_bar.addWidget(btn_save)
        right_layout.addLayout(meta_bar)

        self.note_content_input = QTextEdit()
        self.note_content_input.setPlaceholderText("Write your note content here (Markdown formatted)...")
        right_layout.addWidget(self.note_content_input)

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)
        layout.addWidget(splitter)

        self._load_notes()
        return tab

    def _load_notes(self):
        self.notes_list.clear()
        query = self.notes_search.text().strip().lower()
        rows = db.fetchall("SELECT id, title, category FROM notes ORDER BY updated_at DESC")
        for r in rows:
            if not query or query in r["title"].lower() or query in r["category"].lower():
                item = QListWidgetItem(f"[{r['category']}] {r['title']}")
                item.setData(Qt.UserRole, r["id"])
                self.notes_list.addItem(item)

    def _create_new_note(self):
        self._current_note_id = None
        self.note_title_input.setText("Untitled Note")
        self.note_content_input.clear()
        self.note_title_input.setFocus()

    def _on_note_selected(self, item: QListWidgetItem):
        note_id = item.data(Qt.UserRole)
        row = db.fetchone("SELECT * FROM notes WHERE id=?", (note_id,))
        if row:
            self._current_note_id = row["id"]
            self.note_title_input.setText(row["title"])
            self.note_cat_input.setCurrentText(row["category"])
            self.note_content_input.setText(row["content"] or "")

    def _save_current_note(self):
        title = self.note_title_input.text().strip() or "Untitled Note"
        cat = self.note_cat_input.currentText().strip() or "General"
        content = self.note_content_input.toPlainText()

        if self._current_note_id is None:
            cur = db.execute(
                "INSERT INTO notes (title, content, category) VALUES (?, ?, ?)",
                (title, content, cat)
            )
            self._current_note_id = cur.lastrowid
            db.log_activity("archive", "create_note", title)
        else:
            db.execute(
                "UPDATE notes SET title=?, content=?, category=?, updated_at=datetime('now') WHERE id=?",
                (title, content, cat, self._current_note_id)
            )
            db.log_activity("archive", "update_note", title)

        self._load_notes()
        QMessageBox.information(self, "Note Saved", "Note successfully saved.")

    def _delete_current_note(self):
        if self._current_note_id is None:
            return
        reply = QMessageBox.question(
            self, "Confirm Delete",
            f"Are you sure you want to delete note '{self.note_title_input.text()}'?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            db.execute("DELETE FROM notes WHERE id=?", (self._current_note_id,))
            self._current_note_id = None
            self.note_title_input.clear()
            self.note_content_input.clear()
            self._load_notes()

    def _export_notes(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export Notes as Text", "nexus_notes_export.txt", "Text Files (*.txt)")
        if not path:
            return
        rows = db.fetchall("SELECT title, category, content, created_at FROM notes")
        with open(path, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(f"=== {r['title']} [{r['category']}] ===\nDate: {r['created_at']}\n\n{r['content']}\n\n\n")
        QMessageBox.information(self, "Export Complete", f"Exported {len(rows)} notes to:\n{path}")

    # ── TAB 2: Bookmarks ─────────────────────────────────────────────
    def _build_bookmarks_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)

        add_bar = QHBoxLayout()
        self.bm_title = QLineEdit()
        self.bm_title.setPlaceholderText("Bookmark Title")
        self.bm_url = QLineEdit()
        self.bm_url.setPlaceholderText("https://...")
        self.bm_cat = QComboBox()
        self.bm_cat.setEditable(True)
        self.bm_cat.addItems(["Tools", "Docs", "GitHub", "Reading", "General"])
        btn_add = QPushButton("+ Add Bookmark")
        btn_add.setStyleSheet(f"background-color: {ACCENT_CYAN}22; color: {ACCENT_CYAN}; border: 1px solid {ACCENT_CYAN};")
        btn_add.clicked.connect(self._add_bookmark)

        add_bar.addWidget(self.bm_title)
        add_bar.addWidget(self.bm_url, 1)
        add_bar.addWidget(self.bm_cat)
        add_bar.addWidget(btn_add)
        layout.addLayout(add_bar)

        self.bm_list = QListWidget()
        self.bm_list.itemDoubleClicked.connect(self._open_bookmark)
        layout.addWidget(self.bm_list)

        btn_row = QHBoxLayout()
        btn_open = QPushButton("🌐 Open in Browser")
        btn_open.clicked.connect(self._open_selected_bookmark)
        btn_del = QPushButton("Delete Bookmark")
        btn_del.setStyleSheet(f"border-color: {DANGER}; color: {DANGER};")
        btn_del.clicked.connect(self._delete_selected_bookmark)
        btn_row.addWidget(btn_open)
        btn_row.addStretch()
        btn_row.addWidget(btn_del)
        layout.addLayout(btn_row)

        self._load_bookmarks()
        return tab

    def _load_bookmarks(self):
        self.bm_list.clear()
        rows = db.fetchall("SELECT id, title, url, category FROM bookmarks ORDER BY id DESC")
        for r in rows:
            item = QListWidgetItem(f"[{r['category']}]  {r['title']}  —  {r['url']}")
            item.setData(Qt.UserRole, (r["id"], r["url"]))
            self.bm_list.addItem(item)

    def _add_bookmark(self):
        t = self.bm_title.text().strip()
        u = self.bm_url.text().strip()
        c = self.bm_cat.currentText().strip() or "General"
        if not t or not u:
            QMessageBox.warning(self, "Missing Fields", "Title and URL are required.")
            return
        db.execute("INSERT INTO bookmarks (title, url, category) VALUES (?, ?, ?)", (t, u, c))
        self.bm_title.clear()
        self.bm_url.clear()
        self._load_bookmarks()

    def _open_selected_bookmark(self):
        item = self.bm_list.currentItem()
        if item:
            self._open_bookmark(item)

    def _open_bookmark(self, item: QListWidgetItem):
        data = item.data(Qt.UserRole)
        if data:
            webbrowser.open(data[1])

    def _delete_selected_bookmark(self):
        item = self.bm_list.currentItem()
        if not item:
            return
        data = item.data(Qt.UserRole)
        confirm = QMessageBox.question(self, "Delete Bookmark", "Delete selected bookmark?", QMessageBox.Yes | QMessageBox.No)
        if confirm == QMessageBox.Yes:
            db.execute("DELETE FROM bookmarks WHERE id=?", (data[0],))
            self._load_bookmarks()

    # ── TAB 3: Code Snippets ─────────────────────────────────────────
    def _build_snippets_tab(self) -> QWidget:
        tab = QWidget()
        layout = QHBoxLayout(tab)

        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)

        btn_new_snip = QPushButton("+ New Snippet")
        btn_new_snip.setStyleSheet(f"background-color: {ACCENT_CYAN}22; color: {ACCENT_CYAN}; border: 1px solid {ACCENT_CYAN};")
        btn_new_snip.clicked.connect(self._create_new_snippet)
        left_layout.addWidget(btn_new_snip)

        self.snip_list = QListWidget()
        self.snip_list.itemClicked.connect(self._on_snippet_selected)
        left_layout.addWidget(self.snip_list)

        btn_del_snip = QPushButton("Delete Snippet")
        btn_del_snip.setStyleSheet(f"border-color: {DANGER}; color: {DANGER};")
        btn_del_snip.clicked.connect(self._delete_snippet)
        left_layout.addWidget(btn_del_snip)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)

        top = QHBoxLayout()
        self.snip_title = QLineEdit()
        self.snip_title.setPlaceholderText("Snippet Title...")
        self.snip_lang = QComboBox()
        self.snip_lang.addItems(["Python", "JavaScript", "HTML/CSS", "SQL", "Bash/PowerShell", "JSON", "C++", "Rust", "Other"])
        btn_copy = QPushButton("📋 Copy Code")
        btn_copy.clicked.connect(self._copy_snippet)
        btn_save_snip = QPushButton("Save Snippet")
        btn_save_snip.setStyleSheet(f"background-color: {ACCENT_CYAN}22; color: {ACCENT_CYAN}; border: 1px solid {ACCENT_CYAN};")
        btn_save_snip.clicked.connect(self._save_snippet)

        top.addWidget(QLabel("Title:"))
        top.addWidget(self.snip_title, 1)
        top.addWidget(QLabel("Lang:"))
        top.addWidget(self.snip_lang)
        top.addWidget(btn_copy)
        top.addWidget(btn_save_snip)
        right_layout.addLayout(top)

        self.snip_code = QTextEdit()
        self.snip_code.setFont(QFont("Consolas", 11))
        self.snip_code.setPlaceholderText("// Paste or write code snippet here...")
        right_layout.addWidget(self.snip_code)

        split = QSplitter(Qt.Horizontal)
        split.addWidget(left)
        split.addWidget(right)
        split.setStretchFactor(0, 1)
        split.setStretchFactor(1, 2)
        layout.addWidget(split)

        self._load_snippets()
        return tab

    def _load_snippets(self):
        self.snip_list.clear()
        rows = db.fetchall("SELECT id, title, language FROM snippets ORDER BY updated_at DESC")
        for r in rows:
            item = QListWidgetItem(f"[{r['language']}] {r['title']}")
            item.setData(Qt.UserRole, r["id"])
            self.snip_list.addItem(item)

    def _create_new_snippet(self):
        self._current_snippet_id = None
        self.snip_title.setText("New Snippet")
        self.snip_code.clear()
        self.snip_title.setFocus()

    def _on_snippet_selected(self, item: QListWidgetItem):
        snip_id = item.data(Qt.UserRole)
        row = db.fetchone("SELECT * FROM snippets WHERE id=?", (snip_id,))
        if row:
            self._current_snippet_id = row["id"]
            self.snip_title.setText(row["title"])
            self.snip_lang.setCurrentText(row["language"])
            self.snip_code.setText(row["content"] or "")

    def _save_snippet(self):
        t = self.snip_title.text().strip() or "Untitled Snippet"
        lang = self.snip_lang.currentText()
        code = self.snip_code.toPlainText()

        if self._current_snippet_id is None:
            cur = db.execute("INSERT INTO snippets (title, content, language) VALUES (?, ?, ?)", (t, code, lang))
            self._current_snippet_id = cur.lastrowid
        else:
            db.execute("UPDATE snippets SET title=?, content=?, language=?, updated_at=datetime('now') WHERE id=?",
                       (t, code, lang, self._current_snippet_id))
        self._load_snippets()
        QMessageBox.information(self, "Snippet Saved", "Snippet successfully saved.")

    def _copy_snippet(self):
        from PySide6.QtWidgets import QApplication
        QApplication.clipboard().setText(self.snip_code.toPlainText())
        QMessageBox.information(self, "Copied", "Snippet code copied to clipboard.")

    def _delete_snippet(self):
        if self._current_snippet_id is None:
            return
        if QMessageBox.question(self, "Delete", "Delete selected snippet?", QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            db.execute("DELETE FROM snippets WHERE id=?", (self._current_snippet_id,))
            self._current_snippet_id = None
            self.snip_title.clear()
            self.snip_code.clear()
            self._load_snippets()
