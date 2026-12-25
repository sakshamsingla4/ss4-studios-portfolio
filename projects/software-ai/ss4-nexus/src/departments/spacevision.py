"""
SS4 NEXUS - SPACEVISION Department
Storage intelligence: drives overview, folder analyzer, large files finder, extension analysis.
"""

import os
from collections import defaultdict
import psutil

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QLabel,
    QPushButton, QLineEdit, QFileDialog, QTableWidget,
    QTableWidgetItem, QHeaderView, QProgressBar, QSpinBox,
    QMessageBox, QFrame
)

from src.core.constants import *


class FolderAnalysisThread(QThread):
    progress = Signal(str)
    completed = Signal(list, dict)  # subfolder_sizes, extension_sizes

    def __init__(self, target_dir: str):
        super().__init__()
        self.target_dir = target_dir
        self._running = True

    def run(self):
        folder_sizes = defaultdict(int)
        ext_sizes = defaultdict(int)

        try:
            # Measure top-level items
            for entry in os.scandir(self.target_dir):
                if not self._running:
                    return
                if entry.is_dir(follow_symlinks=False):
                    self.progress.emit(f"Scanning folder: {entry.name}")
                    sz = self._get_dir_size(entry.path, ext_sizes)
                    folder_sizes[entry.path] = sz
                elif entry.is_file(follow_symlinks=False):
                    try:
                        sz = entry.stat().st_size
                        folder_sizes[entry.path] = sz
                        _, ext = os.path.splitext(entry.name.lower())
                        ext_sizes[ext or "(none)"] += sz
                    except OSError:
                        pass
        except OSError:
            pass

        sorted_folders = sorted(folder_sizes.items(), key=lambda x: x[1], reverse=True)
        self.completed.emit(sorted_folders, dict(ext_sizes))

    def _get_dir_size(self, path: str, ext_dict: dict) -> int:
        total = 0
        for root, _, files in os.walk(path):
            if not self._running:
                return total
            for f in files:
                fp = os.path.join(root, f)
                try:
                    sz = os.path.getsize(fp)
                    total += sz
                    _, ext = os.path.splitext(f.lower())
                    ext_dict[ext or "(none)"] += sz
                except OSError:
                    continue
        return total

    def stop(self):
        self._running = False


class LargeFileThread(QThread):
    found_file = Signal(str, int)
    finished_search = Signal()

    def __init__(self, target_dir: str, min_bytes: int):
        super().__init__()
        self.target_dir = target_dir
        self.min_bytes = min_bytes
        self._running = True

    def run(self):
        for root, _, files in os.walk(self.target_dir):
            if not self._running:
                return
            for f in files:
                fp = os.path.join(root, f)
                try:
                    sz = os.path.getsize(fp)
                    if sz >= self.min_bytes:
                        self.found_file.emit(fp, sz)
                except OSError:
                    continue
        self.finished_search.emit()

    def stop(self):
        self._running = False


class SpaceVisionWidget(QWidget):
    """SPACEVISION Department: Storage Intelligence."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        header = QHBoxLayout()
        title = QLabel("SPACEVISION")
        title.setStyleSheet(f"color: {ACCENT_CYAN}; font-size: 18px; font-weight: 700; letter-spacing: 1px;")
        desc = QLabel("Comprehensive storage metrics, folder heatmaps & space reclamation intelligence")
        desc.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px; margin-left: 8px;")
        header.addWidget(title)
        header.addWidget(desc)
        header.addStretch()
        layout.addLayout(header)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_drives_tab(), "Drive Partitions")
        self.tabs.addTab(self._build_folder_tab(), "Folder Breakdown")
        self.tabs.addTab(self._build_large_files_tab(), "Large Files Finder")
        self.tabs.addTab(self._build_ext_tab(), "Extension Distribution")
        layout.addWidget(self.tabs)

    # ── TAB 1: Drives Overview ────────────────────────────────────────
    def _build_drives_tab(self) -> QWidget:
        tab = QWidget()
        l = QVBoxLayout(tab)

        bar = QHBoxLayout()
        btn_refresh = QPushButton("🔄 Refresh Drives")
        btn_refresh.clicked.connect(self._refresh_drives)
        bar.addWidget(QLabel("Mounted Physical & Logical Storage Volumes"))
        bar.addStretch()
        bar.addWidget(btn_refresh)
        l.addLayout(bar)

        self.drives_table = QTableWidget(0, 6)
        self.drives_table.setHorizontalHeaderLabels([
            "Mountpoint", "Type", "File System", "Total Capacity", "Used Space", "Free Available"
        ])
        self.drives_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        l.addWidget(self.drives_table)
        self._refresh_drives()
        return tab

    def _refresh_drives(self):
        self.drives_table.setRowCount(0)
        partitions = psutil.disk_partitions(all=False)
        for row, part in enumerate(partitions):
            try:
                usage = psutil.disk_usage(part.mountpoint)
                total_gb = usage.total / (1024**3)
                used_gb = usage.used / (1024**3)
                free_gb = usage.free / (1024**3)
                pct = usage.percent

                self.drives_table.insertRow(row)
                self.drives_table.setItem(row, 0, QTableWidgetItem(part.mountpoint))
                self.drives_table.setItem(row, 1, QTableWidgetItem(part.opts))
                self.drives_table.setItem(row, 2, QTableWidgetItem(part.fstype))
                self.drives_table.setItem(row, 3, QTableWidgetItem(f"{total_gb:.2f} GB"))
                self.drives_table.setItem(row, 4, QTableWidgetItem(f"{used_gb:.2f} GB ({pct}%)"))
                self.drives_table.setItem(row, 5, QTableWidgetItem(f"{free_gb:.2f} GB"))
            except (PermissionError, OSError):
                continue

    # ── TAB 2: Folder Breakdown ───────────────────────────────────────
    def _build_folder_tab(self) -> QWidget:
        tab = QWidget()
        l = QVBoxLayout(tab)

        top = QHBoxLayout()
        self.folder_input = QLineEdit()
        self.folder_input.setPlaceholderText("Select folder to analyze storage consumption...")
        btn_browse = QPushButton("Browse...")
        btn_browse.clicked.connect(self._browse_folder_analysis)
        btn_scan = QPushButton("Analyze Folder")
        btn_scan.setStyleSheet(f"background-color: {ACCENT_CYAN}22; color: {ACCENT_CYAN}; border: 1px solid {ACCENT_CYAN};")
        btn_scan.clicked.connect(self._start_folder_analysis)

        top.addWidget(QLabel("Folder:"))
        top.addWidget(self.folder_input, 1)
        top.addWidget(btn_browse)
        top.addWidget(btn_scan)
        l.addLayout(top)

        self.folder_status = QLabel("Ready to analyze.")
        self.folder_status.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 11px;")
        l.addWidget(self.folder_status)

        self.folder_table = QTableWidget(0, 3)
        self.folder_table.setHorizontalHeaderLabels(["Name / Path", "Size (MB)", "Size (GB)"])
        self.folder_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        l.addWidget(self.folder_table)
        return tab

    def _browse_folder_analysis(self):
        d = QFileDialog.getExistingDirectory(self, "Select Folder to Analyze")
        if d:
            self.folder_input.setText(d)

    def _start_folder_analysis(self):
        d = self.folder_input.text().strip()
        if not os.path.isdir(d):
            QMessageBox.warning(self, "Invalid Folder", "Please choose a valid directory.")
            return

        self.folder_status.setText("Scanning folder structure...")
        self.folder_table.setRowCount(0)

        self.analysis_thread = FolderAnalysisThread(d)
        self.analysis_thread.progress.connect(self.folder_status.setText)
        self.analysis_thread.completed.connect(self._on_folder_analysis_done)
        self.analysis_thread.start()

    def _on_folder_analysis_done(self, sorted_folders: list, ext_sizes: dict):
        self.folder_status.setText(f"Analysis complete. Analyzed {len(sorted_folders)} top-level items.")
        for row, (path, sz) in enumerate(sorted_folders):
            self.folder_table.insertRow(row)
            self.folder_table.setItem(row, 0, QTableWidgetItem(path))
            self.folder_table.setItem(row, 1, QTableWidgetItem(f"{sz / (1024**2):.2f} MB"))
            self.folder_table.setItem(row, 2, QTableWidgetItem(f"{sz / (1024**3):.4f} GB"))

        # Populate extension analysis tab simultaneously
        self._populate_ext_table(ext_sizes)

    # ── TAB 3: Large Files Finder ────────────────────────────────────
    def _build_large_files_tab(self) -> QWidget:
        tab = QWidget()
        l = QVBoxLayout(tab)

        top = QHBoxLayout()
        self.large_dir_input = QLineEdit()
        self.large_dir_input.setPlaceholderText("Select folder to scan for large files...")
        btn_b = QPushButton("Browse...")
        btn_b.clicked.connect(self._browse_large_dir)

        self.min_size_mb = QSpinBox()
        self.min_size_mb.setRange(1, 100000)
        self.min_size_mb.setValue(100)
        self.min_size_mb.setSuffix(" MB")

        btn_find = QPushButton("Find Large Files")
        btn_find.setStyleSheet(f"background-color: {ACCENT_CYAN}22; color: {ACCENT_CYAN}; border: 1px solid {ACCENT_CYAN};")
        btn_find.clicked.connect(self._start_large_files_scan)

        top.addWidget(QLabel("Folder:"))
        top.addWidget(self.large_dir_input, 1)
        top.addWidget(btn_b)
        top.addWidget(QLabel("Min Size:"))
        top.addWidget(self.min_size_mb)
        top.addWidget(btn_find)
        l.addLayout(top)

        self.large_files_table = QTableWidget(0, 3)
        self.large_files_table.setHorizontalHeaderLabels(["File Path", "Size (MB)", "Size (GB)"])
        self.large_files_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.large_files_table.doubleClicked.connect(self._open_large_file)
        l.addWidget(self.large_files_table)
        return tab

    def _browse_large_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Select Folder for Large Files Scan")
        if d:
            self.large_dir_input.setText(d)

    def _start_large_files_scan(self):
        d = self.large_dir_input.text().strip()
        if not os.path.isdir(d):
            QMessageBox.warning(self, "Invalid Folder", "Please choose a valid directory.")
            return

        self.large_files_table.setRowCount(0)
        min_bytes = self.min_size_mb.value() * 1024 * 1024

        self.large_thread = LargeFileThread(d, min_bytes)
        self.large_thread.found_file.connect(self._on_large_file_found)
        self.large_thread.start()

    def _on_large_file_found(self, path: str, size: int):
        row = self.large_files_table.rowCount()
        self.large_files_table.insertRow(row)
        self.large_files_table.setItem(row, 0, QTableWidgetItem(path))
        self.large_files_table.setItem(row, 1, QTableWidgetItem(f"{size / (1024**2):.2f} MB"))
        self.large_files_table.setItem(row, 2, QTableWidgetItem(f"{size / (1024**3):.4f} GB"))

    def _open_large_file(self, index):
        p = self.large_files_table.item(index.row(), 0).text()
        if os.path.exists(p):
            os.startfile(os.path.dirname(p))

    # ── TAB 4: Extension Distribution ────────────────────────────────
    def _build_ext_tab(self) -> QWidget:
        tab = QWidget()
        l = QVBoxLayout(tab)
        l.addWidget(QLabel("File Extension Aggregates (Populated during Folder Breakdown scan):"))
        self.ext_table = QTableWidget(0, 3)
        self.ext_table.setHorizontalHeaderLabels(["Extension", "Total Size (MB)", "Total Size (GB)"])
        self.ext_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        l.addWidget(self.ext_table)
        return tab

    def _populate_ext_table(self, ext_sizes: dict):
        self.ext_table.setRowCount(0)
        sorted_exts = sorted(ext_sizes.items(), key=lambda x: x[1], reverse=True)
        for row, (ext, sz) in enumerate(sorted_exts):
            self.ext_table.insertRow(row)
            self.ext_table.setItem(row, 0, QTableWidgetItem(ext))
            self.ext_table.setItem(row, 1, QTableWidgetItem(f"{sz / (1024**2):.2f} MB"))
            self.ext_table.setItem(row, 2, QTableWidgetItem(f"{sz / (1024**3):.4f} GB"))
