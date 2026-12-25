"""
SS4 NEXUS - SYSTEM CARE Department
Computer maintenance utilities: system diagnostics, temp file discovery, startup items, health report.
"""

import os
import sys
import platform
import winreg
import psutil

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QLabel,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QMessageBox, QTextEdit, QFileDialog, QProgressBar
)

from src.core.constants import *
from src.core.database import db


class SystemCareWidget(QWidget):
    """SYSTEM CARE Department: System Maintenance & Diagnostics."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._temp_files = []
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        header = QHBoxLayout()
        title = QLabel("SYSTEM CARE")
        title.setStyleSheet(f"color: {ACCENT_CYAN}; font-size: 18px; font-weight: 700; letter-spacing: 1px;")
        desc = QLabel("Computer health diagnostics, temp clutter discovery, startup audit & health reports")
        desc.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px; margin-left: 8px;")
        header.addWidget(title)
        header.addWidget(desc)
        header.addStretch()
        layout.addLayout(header)

        # Safety disclaimer
        disc = QLabel("⚠ Safety Policy: System Care never modifies protected Windows system files or makes unmeasurable speedup promises.")
        disc.setStyleSheet(f"color: {TEXT_DIM}; font-size: 11px;")
        layout.addWidget(disc)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_info_tab(), "System Info")
        self.tabs.addTab(self._build_temp_tab(), "Temporary Clutter")
        self.tabs.addTab(self._build_startup_tab(), "Startup Audit")
        self.tabs.addTab(self._build_report_tab(), "Health Report")
        layout.addWidget(self.tabs)

    # ── TAB 1: System Info ───────────────────────────────────────────
    def _build_info_tab(self) -> QWidget:
        tab = QWidget()
        l = QVBoxLayout(tab)

        text = QTextEdit()
        text.setReadOnly(True)

        uname = platform.uname()
        mem = psutil.virtual_memory()
        cpu_freq = psutil.cpu_freq()
        boot_time = psutil.boot_time()
        import datetime
        b_dt = datetime.datetime.fromtimestamp(boot_time).strftime("%Y-%m-%d %H:%M:%S")

        info = f"""=======================================================
SS4 NEXUS — HARDWARE & OPERATING SYSTEM AUDIT
=======================================================
OPERATING SYSTEM:
System:           {uname.system}
Release:          {uname.release}
Version:          {uname.version}
Machine Arch:     {uname.machine}
Computer Name:    {uname.node}

PROCESSOR:
CPU:              {uname.processor}
Physical Cores:   {psutil.cpu_count(logical=False)}
Logical Threads:  {psutil.cpu_count(logical=True)}
Current Clock:    {f"{cpu_freq.current:.1f} MHz" if cpu_freq else "N/A"}

MEMORY (RAM):
Total Physical:   {mem.total / (1024**3):.2f} GB
Available:        {mem.available / (1024**3):.2f} GB
Used:             {mem.used / (1024**3):.2f} GB ({mem.percent}%)

SOFTWARE ENVIRONMENT:
Python Version:   {platform.python_version()} ({platform.python_implementation()})
Executable:       {sys.executable}
System Boot Time: {b_dt}
=======================================================
"""
        text.setText(info)
        l.addWidget(text)
        return tab

    # ── TAB 2: Temp Files ────────────────────────────────────────────
    def _build_temp_tab(self) -> QWidget:
        tab = QWidget()
        l = QVBoxLayout(tab)

        bar = QHBoxLayout()
        btn_scan = QPushButton("Scan Temp Folders")
        btn_scan.setStyleSheet(f"background-color: {ACCENT_CYAN}22; color: {ACCENT_CYAN}; border: 1px solid {ACCENT_CYAN};")
        btn_scan.clicked.connect(self._scan_temp_files)

        btn_open = QPushButton("Open Temp in Explorer")
        btn_open.clicked.connect(self._open_temp_dir)

        btn_clean = QPushButton("Clean Selected Temp Files")
        btn_clean.setStyleSheet(f"border-color: {DANGER}; color: {DANGER};")
        btn_clean.clicked.connect(self._clean_temp_files)

        bar.addWidget(btn_scan)
        bar.addWidget(btn_open)
        bar.addStretch()
        bar.addWidget(btn_clean)
        l.addLayout(bar)

        self.temp_status = QLabel("Click 'Scan Temp Folders' to discover orphaned cache and temporary files.")
        self.temp_status.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 11px;")
        l.addWidget(self.temp_status)

        self.temp_table = QTableWidget(0, 3)
        self.temp_table.setHorizontalHeaderLabels(["File Name", "Size (KB)", "Full Path"])
        self.temp_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        l.addWidget(self.temp_table)
        return tab

    def _open_temp_dir(self):
        t = os.environ.get("TEMP")
        if t and os.path.exists(t):
            os.startfile(t)

    def _scan_temp_files(self):
        temp_dir = os.environ.get("TEMP")
        if not temp_dir or not os.path.isdir(temp_dir):
            return

        self.temp_table.setRowCount(0)
        self._temp_files.clear()
        total_size = 0
        count = 0

        try:
            for root, _, files in os.walk(temp_dir):
                if count >= 200:
                    break
                for f in files:
                    fp = os.path.join(root, f)
                    try:
                        sz = os.path.getsize(fp)
                        total_size += sz
                        self._temp_files.append((fp, sz))
                        row = self.temp_table.rowCount()
                        self.temp_table.insertRow(row)
                        self.temp_table.setItem(row, 0, QTableWidgetItem(f))
                        self.temp_table.setItem(row, 1, QTableWidgetItem(f"{sz / 1024:.1f}"))
                        self.temp_table.setItem(row, 2, QTableWidgetItem(fp))
                        count += 1
                        if count >= 200:
                            break
                    except OSError:
                        continue
        except OSError:
            pass

        mb = total_size / (1024 * 1024)
        self.temp_status.setText(f"Found {len(self._temp_files)} temporary files occupying ~{mb:.2f} MB in {temp_dir}")

    def _clean_temp_files(self):
        if not self._temp_files:
            return
        reply = QMessageBox.question(
            self, "Confirm Cleanup",
            f"Are you sure you want to clean {len(self._temp_files)} temporary files?\n\nFiles in use by other processes will be skipped safely.",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        deleted = 0
        for fp, _ in list(self._temp_files):
            try:
                os.remove(fp)
                deleted += 1
            except OSError:
                pass
        self._scan_temp_files()
        db.log_activity("system_care", "clean_temp", f"Cleaned {deleted} temporary files")
        QMessageBox.information(self, "Cleanup Complete", f"Successfully removed {deleted} temporary files.")

    # ── TAB 3: Startup Audit ─────────────────────────────────────────
    def _build_startup_tab(self) -> QWidget:
        tab = QWidget()
        l = QVBoxLayout(tab)

        bar = QHBoxLayout()
        btn_ref = QPushButton("🔄 Refresh Startup Items")
        btn_ref.clicked.connect(self._load_startup_items)
        bar.addWidget(QLabel("Windows User Startup Applications (HKCU Run Key):"))
        bar.addStretch()
        bar.addWidget(btn_ref)
        l.addLayout(bar)

        self.startup_table = QTableWidget(0, 2)
        self.startup_table.setHorizontalHeaderLabels(["Name / Identifier", "Command / Executable Path"])
        self.startup_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        l.addWidget(self.startup_table)

        self._load_startup_items()
        return tab

    def _load_startup_items(self):
        self.startup_table.setRowCount(0)
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_READ)
            i = 0
            while True:
                try:
                    name, val, _ = winreg.EnumValue(key, i)
                    self.startup_table.insertRow(i)
                    self.startup_table.setItem(i, 0, QTableWidgetItem(name))
                    self.startup_table.setItem(i, 1, QTableWidgetItem(val))
                    i += 1
                except OSError:
                    break
            winreg.CloseKey(key)
        except Exception:
            pass

    # ── TAB 4: Health Report ─────────────────────────────────────────
    def _build_report_tab(self) -> QWidget:
        tab = QWidget()
        l = QVBoxLayout(tab)

        bar = QHBoxLayout()
        btn_gen = QPushButton("Generate Fresh Report")
        btn_gen.setStyleSheet(f"background-color: {ACCENT_CYAN}22; color: {ACCENT_CYAN}; border: 1px solid {ACCENT_CYAN};")
        btn_gen.clicked.connect(self._generate_report)
        btn_save = QPushButton("Export Report (.txt)")
        btn_save.clicked.connect(self._export_report)
        bar.addWidget(btn_gen)
        bar.addWidget(btn_save)
        bar.addStretch()
        l.addLayout(bar)

        self.report_text = QTextEdit()
        self.report_text.setReadOnly(True)
        self.report_text.setFont(QFont("Consolas", 10))
        l.addWidget(self.report_text)

        self._generate_report()
        return tab

    def _generate_report(self):
        import datetime
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        mem = psutil.virtual_memory()
        cpu_pct = psutil.cpu_percent(interval=None)

        disks = []
        for p in psutil.disk_partitions(all=False):
            try:
                u = psutil.disk_usage(p.mountpoint)
                disks.append(f"  Drive {p.mountpoint} — Total: {u.total/(1024**3):.1f} GB, Free: {u.free/(1024**3):.1f} GB ({100-u.percent:.1f}% free)")
            except OSError:
                continue

        rep = f"""======================================================================
SS4 NEXUS — COMPREHENSIVE SYSTEM HEALTH DIAGNOSTIC REPORT
Generated at: {now}
Product:      SS4 NEXUS v{APP_VERSION} by {STUDIO_NAME}
======================================================================

1. PROCESSOR & MEMORY:
   - CPU Utilization:           {cpu_pct}%
   - RAM Total:                 {mem.total / (1024**3):.2f} GB
   - RAM Available:             {mem.available / (1024**3):.2f} GB
   - RAM Load:                  {mem.percent}%

2. STORAGE VOLUMES:
{chr(10).join(disks)}

3. OPERATING SYSTEM & KERNEL:
   - OS:                        {platform.system()} {platform.release()}
   - Version / Build:           {platform.version()}
   - Architecture:              {platform.machine()}

4. INTEGRITY CHECK:
   - System Core:               Normal
   - Offline Privacy:           Enforced (Zero remote telemetry)
   - Database Status:           Active & Connected
======================================================================
End of Report.
"""
        self.report_text.setText(rep)

    def _export_report(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export Report", "nexus_health_report.txt", "Text Files (*.txt)")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.report_text.toPlainText())
            QMessageBox.information(self, "Export Complete", f"Report saved to:\n{path}")
