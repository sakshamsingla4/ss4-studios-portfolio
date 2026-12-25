"""
SS4 NEXUS - FILE COMMAND Department
Advanced local file management: browser, batch rename, duplicate finder, inspector, search.
"""

import os
import shutil
import hashlib
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QDir, QThread, Signal
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QLabel,
    QPushButton, QLineEdit, QFileDialog, QMessageBox, QTableWidget,
    QTableWidgetItem, QHeaderView, QTreeView, QFileSystemModel,
    QComboBox, QSpinBox, QCheckBox, QSplitter, QProgressBar, QTextEdit
)

from src.core.constants import *
from src.core.database import db


class DuplicateScanThread(QThread):
    progress = Signal(str, int)
    found_duplicates = Signal(dict)
    finished_scan = Signal()

    def __init__(self, directory: str):
        super().__init__()
        self.directory = directory
        self._is_running = True

    def run(self):
        size_map = {}
        # Step 1: Group by file size
        for root, _, files in os.walk(self.directory):
            if not self._is_running:
                return
            for f in files:
                filepath = os.path.join(root, f)
                try:
                    sz = os.path.getsize(filepath)
                    if sz > 0:
                        size_map.setdefault(sz, []).append(filepath)
                except (OSError, PermissionError):
                    continue

        # Step 2: Hash files with identical sizes
        potential = [paths for paths in size_map.values() if len(paths) > 1]
        hash_map = {}
        total = sum(len(p) for p in potential)
        done = 0

        for paths in potential:
            for p in paths:
                if not self._is_running:
                    return
                done += 1
                self.progress.emit(os.path.basename(p), int((done / max(total, 1)) * 100))
                try:
                    h = hashlib.sha256()
                    with open(p, "rb") as fh:
                        while chunk := fh.read(65536):
                            h.update(chunk)
                    digest = h.hexdigest()
                    hash_map.setdefault(digest, []).append(p)
                except (OSError, PermissionError):
                    continue

        duplicates = {k: v for k, v in hash_map.items() if len(v) > 1}
        self.found_duplicates.emit(duplicates)
        self.finished_scan.emit()

    def stop(self):
        self._is_running = False


class FileCommandWidget(QWidget):
    """FILE COMMAND Department: Advanced File Management."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(12)

        # Header
        header = QHBoxLayout()
        title = QLabel("FILE COMMAND")
        title.setStyleSheet(f"color: {ACCENT_CYAN}; font-size: 18px; font-weight: 700; letter-spacing: 1px;")
        desc = QLabel("Advanced local file management, bulk utilities & integrity inspection")
        desc.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px; margin-left: 8px;")
        header.addWidget(title)
        header.addWidget(desc)
        header.addStretch()
        main_layout.addLayout(header)

        # Tabs
        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_browser_tab(), "File Browser")
        self.tabs.addTab(self._build_rename_tab(), "Batch Rename")
        self.tabs.addTab(self._build_duplicate_tab(), "Duplicate Finder")
        self.tabs.addTab(self._build_inspector_tab(), "File Inspector")
        self.tabs.addTab(self._build_search_tab(), "File Search")
        main_layout.addWidget(self.tabs)

    # ── TAB 1: File Browser ──────────────────────────────────────────
    def _build_browser_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)

        nav_bar = QHBoxLayout()
        self.path_input = QLineEdit(QDir.homePath())
        btn_up = QPushButton("⬆ Up")
        btn_browse = QPushButton("📁 Browse...")
        btn_open = QPushButton("Open in Explorer")

        nav_bar.addWidget(QLabel("Path:"))
        nav_bar.addWidget(self.path_input, 1)
        nav_bar.addWidget(btn_up)
        nav_bar.addWidget(btn_browse)
        nav_bar.addWidget(btn_open)
        layout.addLayout(nav_bar)

        self.fs_model = QFileSystemModel()
        self.fs_model.setRootPath(QDir.rootPath())
        self.fs_view = QTreeView()
        self.fs_view.setModel(self.fs_model)
        self.fs_view.setRootIndex(self.fs_model.index(QDir.homePath()))
        self.fs_view.setColumnWidth(0, 320)
        self.fs_view.setSortingEnabled(True)
        layout.addWidget(self.fs_view)

        btn_up.clicked.connect(self._browser_go_up)
        btn_browse.clicked.connect(self._browser_browse)
        btn_open.clicked.connect(self._browser_open_explorer)
        self.path_input.returnPressed.connect(self._browser_path_changed)
        self.fs_view.doubleClicked.connect(self._browser_item_double_clicked)
        return tab

    def _browser_path_changed(self):
        p = self.path_input.text()
        if os.path.isdir(p):
            self.fs_view.setRootIndex(self.fs_model.index(p))

    def _browser_go_up(self):
        curr = self.path_input.text()
        parent = os.path.dirname(curr)
        if os.path.isdir(parent):
            self.path_input.setText(parent)
            self._browser_path_changed()

    def _browser_browse(self):
        d = QFileDialog.getExistingDirectory(self, "Select Directory", self.path_input.text())
        if d:
            self.path_input.setText(d)
            self._browser_path_changed()

    def _browser_open_explorer(self):
        p = self.path_input.text()
        if os.path.exists(p):
            os.startfile(p)

    def _browser_item_double_clicked(self, index):
        p = self.fs_model.filePath(index)
        if os.path.isdir(p):
            self.path_input.setText(p)
            self.fs_view.setRootIndex(index)
        elif os.path.isfile(p):
            try:
                os.startfile(p)
            except Exception as e:
                QMessageBox.warning(self, "Open File", f"Could not open file:\n{e}")

    # ── TAB 2: Batch Rename ──────────────────────────────────────────
    def _build_rename_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)

        top = QHBoxLayout()
        self.rename_dir_input = QLineEdit()
        self.rename_dir_input.setPlaceholderText("Select folder containing files to rename...")
        btn_dir = QPushButton("Browse...")
        btn_dir.clicked.connect(self._pick_rename_dir)
        top.addWidget(QLabel("Folder:"))
        top.addWidget(self.rename_dir_input, 1)
        top.addWidget(btn_dir)
        layout.addLayout(top)

        opts = QHBoxLayout()
        self.rename_prefix = QLineEdit()
        self.rename_prefix.setPlaceholderText("Prefix")
        self.rename_suffix = QLineEdit()
        self.rename_suffix.setPlaceholderText("Suffix")
        self.rename_find = QLineEdit()
        self.rename_find.setPlaceholderText("Find text")
        self.rename_replace = QLineEdit()
        self.rename_replace.setPlaceholderText("Replace with")
        self.rename_seq = QCheckBox("Add numbering (01, 02...)")

        opts.addWidget(QLabel("Prefix:"))
        opts.addWidget(self.rename_prefix)
        opts.addWidget(QLabel("Suffix:"))
        opts.addWidget(self.rename_suffix)
        opts.addWidget(QLabel("Find:"))
        opts.addWidget(self.rename_find)
        opts.addWidget(QLabel("Replace:"))
        opts.addWidget(self.rename_replace)
        opts.addWidget(self.rename_seq)
        layout.addLayout(opts)

        btn_row = QHBoxLayout()
        btn_preview = QPushButton("Preview Rename")
        btn_preview.clicked.connect(self._preview_rename)
        btn_apply = QPushButton("Apply Rename")
        btn_apply.setStyleSheet(f"background-color: {ACCENT_CYAN}22; color: {ACCENT_CYAN}; border: 1px solid {ACCENT_CYAN};")
        btn_apply.clicked.connect(self._apply_rename)
        btn_row.addStretch()
        btn_row.addWidget(btn_preview)
        btn_row.addWidget(btn_apply)
        layout.addLayout(btn_row)

        self.rename_table = QTableWidget(0, 3)
        self.rename_table.setHorizontalHeaderLabels(["Original Name", "New Name", "Status"])
        self.rename_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.rename_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        layout.addWidget(self.rename_table)
        return tab

    def _pick_rename_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Select Folder for Batch Rename")
        if d:
            self.rename_dir_input.setText(d)
            self._preview_rename()

    def _preview_rename(self):
        d = self.rename_dir_input.text().strip()
        if not os.path.isdir(d):
            return
        files = [f for f in os.listdir(d) if os.path.isfile(os.path.join(d, f))]
        self.rename_table.setRowCount(len(files))

        prefix = self.rename_prefix.text()
        suffix = self.rename_suffix.text()
        find_t = self.rename_find.text()
        repl_t = self.rename_replace.text()
        use_seq = self.rename_seq.isChecked()

        for i, fname in enumerate(files):
            stem, ext = os.path.splitext(fname)
            new_stem = stem
            if find_t:
                new_stem = new_stem.replace(find_t, repl_t)
            if prefix:
                new_stem = prefix + new_stem
            if suffix:
                new_stem = new_stem + suffix
            if use_seq:
                new_stem = f"{new_stem}_{i+1:02d}"

            new_name = new_stem + ext
            self.rename_table.setItem(i, 0, QTableWidgetItem(fname))
            self.rename_table.setItem(i, 1, QTableWidgetItem(new_name))
            status = "No change" if new_name == fname else "Will Rename"
            self.rename_table.setItem(i, 2, QTableWidgetItem(status))

    def _apply_rename(self):
        d = self.rename_dir_input.text().strip()
        if not os.path.isdir(d):
            return
        rows = self.rename_table.rowCount()
        if rows == 0:
            return

        reply = QMessageBox.question(
            self, "Confirm Batch Rename",
            f"Are you sure you want to rename {rows} files in:\n{d}?\n\nThis cannot be undone automatically.",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        count = 0
        for i in range(rows):
            orig = self.rename_table.item(i, 0).text()
            new = self.rename_table.item(i, 1).text()
            if orig != new:
                src = os.path.join(d, orig)
                dst = os.path.join(d, new)
                try:
                    os.rename(src, dst)
                    self.rename_table.setItem(i, 2, QTableWidgetItem("Success"))
                    count += 1
                except Exception as e:
                    self.rename_table.setItem(i, 2, QTableWidgetItem(f"Error: {e}"))
        db.log_activity("file_command", "batch_rename", f"Renamed {count} files in {d}")
        QMessageBox.information(self, "Batch Rename Complete", f"Successfully renamed {count} files.")

    # ── TAB 3: Duplicate Finder ──────────────────────────────────────
    def _build_duplicate_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)

        top = QHBoxLayout()
        self.dup_dir_input = QLineEdit()
        self.dup_dir_input.setPlaceholderText("Select folder to scan for identical files...")
        btn_dir = QPushButton("Browse...")
        btn_dir.clicked.connect(self._pick_dup_dir)
        btn_scan = QPushButton("Start Duplicate Scan")
        btn_scan.setStyleSheet(f"background-color: {ACCENT_CYAN}22; color: {ACCENT_CYAN}; border: 1px solid {ACCENT_CYAN};")
        btn_scan.clicked.connect(self._start_dup_scan)

        top.addWidget(QLabel("Scan Directory:"))
        top.addWidget(self.dup_dir_input, 1)
        top.addWidget(btn_dir)
        top.addWidget(btn_scan)
        layout.addLayout(top)

        self.dup_progress = QProgressBar()
        self.dup_progress.setVisible(False)
        layout.addWidget(self.dup_progress)

        self.dup_status = QLabel("Ready. Select a folder and click Start Duplicate Scan.")
        self.dup_status.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 11px;")
        layout.addWidget(self.dup_status)

        self.dup_table = QTableWidget(0, 3)
        self.dup_table.setHorizontalHeaderLabels(["Group / Hash", "Duplicate File Path", "Size (Bytes)"])
        self.dup_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        layout.addWidget(self.dup_table)

        btn_row = QHBoxLayout()
        btn_del = QPushButton("Delete Selected Duplicate File")
        btn_del.setStyleSheet(f"border-color: {DANGER}; color: {DANGER};")
        btn_del.clicked.connect(self._delete_selected_duplicate)
        btn_row.addWidget(QLabel("Note: Never automatically deletes files. Select row and confirm."))
        btn_row.addStretch()
        btn_row.addWidget(btn_del)
        layout.addLayout(btn_row)

        return tab

    def _pick_dup_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Select Folder for Duplicate Scan")
        if d:
            self.dup_dir_input.setText(d)

    def _start_dup_scan(self):
        d = self.dup_dir_input.text().strip()
        if not os.path.isdir(d):
            QMessageBox.warning(self, "Invalid Directory", "Please select a valid folder.")
            return

        self.dup_progress.setVisible(True)
        self.dup_progress.setValue(0)
        self.dup_status.setText("Scanning directory and computing file hashes...")
        self.dup_table.setRowCount(0)

        self.scan_thread = DuplicateScanThread(d)
        self.scan_thread.progress.connect(self._on_dup_progress)
        self.scan_thread.found_duplicates.connect(self._on_dup_found)
        self.scan_thread.finished_scan.connect(self._on_dup_finished)
        self.scan_thread.start()

    def _on_dup_progress(self, filename: str, pct: int):
        self.dup_progress.setValue(pct)
        self.dup_status.setText(f"Checking: {filename}")

    def _on_dup_found(self, dup_dict: dict):
        total_dups = sum(len(paths) - 1 for paths in dup_dict.values())
        row = 0
        for h, paths in dup_dict.items():
            for idx, p in enumerate(paths):
                self.dup_table.insertRow(row)
                grp_label = f"Match ({h[:8]}...)" if idx == 0 else "Duplicate"
                sz = str(os.path.getsize(p)) if os.path.exists(p) else "?"
                self.dup_table.setItem(row, 0, QTableWidgetItem(grp_label))
                self.dup_table.setItem(row, 1, QTableWidgetItem(p))
                self.dup_table.setItem(row, 2, QTableWidgetItem(sz))
                row += 1
        self.dup_status.setText(f"Scan complete. Found {total_dups} duplicate file copies.")

    def _on_dup_finished(self):
        self.dup_progress.setVisible(False)

    def _delete_selected_duplicate(self):
        curr_row = self.dup_table.currentRow()
        if curr_row < 0:
            QMessageBox.information(self, "Selection Required", "Please select a file row in the duplicates table.")
            return

        filepath = self.dup_table.item(curr_row, 1).text()
        if not os.path.isfile(filepath):
            QMessageBox.warning(self, "File Not Found", "The selected file no longer exists.")
            return

        confirm = QMessageBox.question(
            self, "Confirm Delete",
            f"Are you sure you want to permanently delete:\n{filepath}?\n\nThis cannot be undone.",
            QMessageBox.Yes | QMessageBox.No
        )
        if confirm == QMessageBox.Yes:
            try:
                os.remove(filepath)
                self.dup_table.removeRow(curr_row)
                db.log_activity("file_command", "delete_duplicate", f"Deleted {filepath}")
                QMessageBox.information(self, "Deleted", "File successfully deleted.")
            except Exception as e:
                QMessageBox.critical(self, "Error Deleting", str(e))

    # ── TAB 4: File Inspector ────────────────────────────────────────
    def _build_inspector_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)

        top = QHBoxLayout()
        self.insp_path_input = QLineEdit()
        self.insp_path_input.setPlaceholderText("Select file to inspect...")
        btn_pick = QPushButton("Select File...")
        btn_pick.clicked.connect(self._inspect_file_dialog)
        top.addWidget(QLabel("File:"))
        top.addWidget(self.insp_path_input, 1)
        top.addWidget(btn_pick)
        layout.addLayout(top)

        self.insp_output = QTextEdit()
        self.insp_output.setReadOnly(True)
        layout.addWidget(self.insp_output)
        return tab

    def _inspect_file_dialog(self):
        f, _ = QFileDialog.getOpenFileName(self, "Select File to Inspect")
        if f:
            self.insp_path_input.setText(f)
            self._inspect_file(f)

    def _inspect_file(self, filepath: str):
        if not os.path.isfile(filepath):
            self.insp_output.setText("File does not exist.")
            return

        stat = os.stat(filepath)
        size_bytes = stat.st_size
        size_kb = size_bytes / 1024
        size_mb = size_kb / 1024

        created = datetime.fromtimestamp(stat.st_ctime).strftime("%Y-%m-%d %H:%M:%S")
        modified = datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
        accessed = datetime.fromtimestamp(stat.st_atime).strftime("%Y-%m-%d %H:%M:%S")

        # Hashes
        h_md5 = hashlib.md5()
        h_sha256 = hashlib.sha256()
        with open(filepath, "rb") as fh:
            while chunk := fh.read(65536):
                h_md5.update(chunk)
                h_sha256.update(chunk)

        report = f"""=======================================================
SS4 NEXUS — FILE INSPECTION REPORT
=======================================================
File Name:       {os.path.basename(filepath)}
Full Path:       {filepath}
Extension:       {os.path.splitext(filepath)[1]}
Size:            {size_bytes:,} bytes ({size_kb:.2f} KB / {size_mb:.2f} MB)

TIMESTAMPS:
Created:         {created}
Modified:        {modified}
Last Accessed:   {accessed}

INTEGRITY HASHES:
MD5:             {h_md5.hexdigest()}
SHA-256:         {h_sha256.hexdigest()}

ATTRIBUTES:
Readable:        {os.access(filepath, os.R_OK)}
Writable:        {os.access(filepath, os.W_OK)}
Executable:      {os.access(filepath, os.X_OK)}
=======================================================
"""
        self.insp_output.setText(report)
        db.log_activity("file_command", "inspect_file", filepath)

    # ── TAB 5: File Search ───────────────────────────────────────────
    def _build_search_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)

        bar = QHBoxLayout()
        self.search_dir_input = QLineEdit(QDir.homePath())
        btn_dir = QPushButton("Browse...")
        btn_dir.clicked.connect(self._pick_search_dir)
        self.search_pattern = QLineEdit()
        self.search_pattern.setPlaceholderText("Search keyword or pattern (e.g. *.py, report)...")
        btn_search = QPushButton("Search")
        btn_search.setStyleSheet(f"background-color: {ACCENT_CYAN}22; color: {ACCENT_CYAN}; border: 1px solid {ACCENT_CYAN};")
        btn_search.clicked.connect(self._run_file_search)

        bar.addWidget(QLabel("Folder:"))
        bar.addWidget(self.search_dir_input, 1)
        bar.addWidget(btn_dir)
        bar.addWidget(QLabel("Pattern:"))
        bar.addWidget(self.search_pattern, 1)
        bar.addWidget(btn_search)
        layout.addLayout(bar)

        self.search_results = QTableWidget(0, 3)
        self.search_results.setHorizontalHeaderLabels(["File Name", "Path", "Size"])
        self.search_results.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.search_results.doubleClicked.connect(self._open_searched_file)
        layout.addWidget(self.search_results)
        return tab

    def _pick_search_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Select Search Folder")
        if d:
            self.search_dir_input.setText(d)

    def _run_file_search(self):
        d = self.search_dir_input.text().strip()
        pattern = self.search_pattern.text().strip().lower()
        if not os.path.isdir(d):
            return

        self.search_results.setRowCount(0)
        row = 0
        count = 0
        for root, _, files in os.walk(d):
            if count >= 300:
                break
            for f in files:
                if pattern in f.lower():
                    full_p = os.path.join(root, f)
                    sz = str(os.path.getsize(full_p)) if os.path.exists(full_p) else "0"
                    self.search_results.insertRow(row)
                    self.search_results.setItem(row, 0, QTableWidgetItem(f))
                    self.search_results.setItem(row, 1, QTableWidgetItem(full_p))
                    self.search_results.setItem(row, 2, QTableWidgetItem(sz))
                    row += 1
                    count += 1

    def _open_searched_file(self, index):
        row = index.row()
        p = self.search_results.item(row, 1).text()
        if os.path.exists(p):
            os.startfile(p)
