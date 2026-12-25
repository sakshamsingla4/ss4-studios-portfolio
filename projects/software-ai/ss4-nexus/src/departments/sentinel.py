"""
SS4 NEXUS - SENTINEL Department
Security inspection utilities: processes, startup items, file hashing, security checklist.

DISCLAIMER: SENTINEL is NOT an antivirus or security product. It provides
informational utilities only. Always use dedicated security software for protection.
"""

import os
import hashlib
import subprocess
import winreg
from datetime import datetime

from PySide6.QtCore import Qt, QThread, Signal as QSignal
from PySide6.QtGui import QFont, QColor
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTabWidget, QTableWidget, QTableWidgetItem, QHeaderView,
    QFrame, QLineEdit, QTextEdit, QFileDialog, QMessageBox, QScrollArea
)

from src.core.constants import (
    COLOR_BG_DEEP, COLOR_BG_PANEL, COLOR_BG_CARD,
    COLOR_ACCENT_CYAN, COLOR_TEXT_PRIMARY, COLOR_TEXT_SECONDARY,
    COLOR_TEXT_DIM, COLOR_BORDER, COLOR_SUCCESS, COLOR_WARNING, COLOR_DANGER
)


CARD_STYLE = f"QFrame {{ background: {COLOR_BG_CARD}; border: 1px solid {COLOR_BORDER}; border-radius: 10px; }}"
TAB_STYLE = f"""
    QTabWidget::pane {{ border: 1px solid {COLOR_BORDER}; background: {COLOR_BG_PANEL}; border-radius: 8px; }}
    QTabBar::tab {{
        background: {COLOR_BG_CARD}; color: {COLOR_TEXT_SECONDARY};
        padding: 8px 18px; border-radius: 6px 6px 0 0;
        margin-right: 2px; font-size: 11px;
    }}
    QTabBar::tab:selected {{ background: {COLOR_BG_PANEL}; color: {COLOR_ACCENT_CYAN}; border-bottom: 2px solid {COLOR_ACCENT_CYAN}; }}
    QTabBar::tab:hover {{ color: {COLOR_TEXT_PRIMARY}; }}
"""
TABLE_STYLE = f"""
    QTableWidget {{ background: {COLOR_BG_CARD}; border: none; color: {COLOR_TEXT_PRIMARY}; font-size: 11px; gridline-color: {COLOR_BORDER}; }}
    QHeaderView::section {{ background: {COLOR_BG_PANEL}; color: {COLOR_ACCENT_CYAN}; border: none; border-bottom: 1px solid {COLOR_BORDER}; padding: 6px; font-weight: 600; }}
    QTableWidget::item {{ padding: 4px 8px; }}
    QTableWidget::item:selected {{ background: #162540; color: {COLOR_ACCENT_CYAN}; }}
"""
BTN_STYLE = f"""
    QPushButton {{
        background: {COLOR_BG_PANEL}; border: 1px solid {COLOR_BORDER}; border-radius: 6px;
        color: {COLOR_TEXT_PRIMARY}; font-size: 11px; padding: 7px 16px;
    }}
    QPushButton:hover {{ border-color: {COLOR_ACCENT_CYAN}; color: {COLOR_ACCENT_CYAN}; }}
    QPushButton:pressed {{ background: {COLOR_BG_DEEP}; }}
"""
INPUT_STYLE = f"""
    QLineEdit, QTextEdit {{
        background: {COLOR_BG_DEEP}; border: 1px solid {COLOR_BORDER}; border-radius: 6px;
        color: {COLOR_TEXT_PRIMARY}; font-size: 11px; padding: 6px 10px;
    }}
    QLineEdit:focus, QTextEdit:focus {{ border-color: {COLOR_ACCENT_CYAN}; }}
"""


def _section_label(text: str) -> QLabel:
    lbl = QLabel(text.upper())
    lbl.setStyleSheet(f"color: {COLOR_ACCENT_CYAN}; font-weight: 700; font-size: 13px;")
    return lbl


class HashWorker(QThread):
    """Background thread for file hashing."""
    result = QSignal(str, str, str)  # md5, sha256, error

    def __init__(self, path: str):
        super().__init__()
        self._path = path

    def run(self):
        try:
            md5 = hashlib.md5()
            sha256 = hashlib.sha256()
            with open(self._path, "rb") as f:
                for chunk in iter(lambda: f.read(65536), b""):
                    md5.update(chunk)
                    sha256.update(chunk)
            self.result.emit(md5.hexdigest(), sha256.hexdigest(), "")
        except Exception as e:
            self.result.emit("", "", str(e))


class SentinelWidget(QWidget):
    """
    SENTINEL - Security inspection utilities.
    Provides process inspection, startup management, file hashing, and security checklist.

    DISCLAIMER: This is NOT an antivirus or security product. It provides
    informational utilities only. Always use dedicated security software for protection.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    # ------------------------------------------------------------------ UI --

    def _setup_ui(self):
        self.setStyleSheet(f"background: {COLOR_BG_DEEP}; color: {COLOR_TEXT_PRIMARY};")
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(12)

        # Disclaimer banner
        disclaimer = QLabel(
            "⚠  DISCLAIMER: SENTINEL is not an antivirus or security product. "
            "It provides informational utilities only. Use dedicated security software for protection."
        )
        disclaimer.setStyleSheet(f"""
            QLabel {{
                background: #2a1800;
                border: 1px solid {COLOR_WARNING};
                border-radius: 7px;
                color: {COLOR_WARNING};
                font-size: 11px;
                padding: 8px 14px;
            }}
        """)
        disclaimer.setWordWrap(True)
        root.addWidget(disclaimer)

        # Tabs
        tabs = QTabWidget()
        tabs.setStyleSheet(TAB_STYLE)
        tabs.addTab(self._build_processes_tab(), "🔍 Processes")
        tabs.addTab(self._build_startup_tab(), "🚀 Startup Apps")
        tabs.addTab(self._build_file_inspector_tab(), "📄 File Inspector")
        tabs.addTab(self._build_security_checklist_tab(), "✅ Security Checklist")
        root.addWidget(tabs)

    # ---------------------------------------------------------------- Tabs --

    def _build_processes_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        btn_row = QHBoxLayout()
        refresh_btn = QPushButton("🔄 Refresh")
        refresh_btn.setStyleSheet(BTN_STYLE)
        self.proc_search = QLineEdit()
        self.proc_search.setPlaceholderText("Filter by name…")
        self.proc_search.setStyleSheet(INPUT_STYLE)
        self.proc_search.textChanged.connect(self._filter_processes)
        refresh_btn.clicked.connect(self._load_processes)
        btn_row.addWidget(self.proc_search)
        btn_row.addStretch()
        btn_row.addWidget(refresh_btn)
        layout.addLayout(btn_row)

        self.proc_table = QTableWidget(0, 4)
        self.proc_table.setHorizontalHeaderLabels(["Name", "PID", "Status", "Path"])
        self.proc_table.setStyleSheet(TABLE_STYLE)
        self.proc_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        self.proc_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.proc_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.proc_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.proc_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.proc_table.verticalHeader().setVisible(False)
        self.proc_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        layout.addWidget(self.proc_table)

        self._all_procs: list[tuple] = []
        self._load_processes()
        return w

    def _load_processes(self):
        import psutil
        self._all_procs = []
        try:
            for p in psutil.process_iter(["pid", "name", "status", "exe"]):
                try:
                    info = p.info
                    self._all_procs.append((
                        info.get("name") or "?",
                        str(info.get("pid") or ""),
                        info.get("status") or "?",
                        info.get("exe") or ""
                    ))
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
        except Exception:
            pass
        self._filter_processes()

    def _filter_processes(self):
        query = self.proc_search.text().lower()
        filtered = [p for p in self._all_procs if query in p[0].lower()] if query else self._all_procs
        self.proc_table.setRowCount(len(filtered))
        for row, (name, pid, status, path) in enumerate(filtered):
            self.proc_table.setItem(row, 0, QTableWidgetItem(name))
            self.proc_table.setItem(row, 1, QTableWidgetItem(pid))
            status_item = QTableWidgetItem(status)
            status_item.setForeground(QColor(COLOR_SUCCESS if status == "running" else COLOR_TEXT_DIM))
            self.proc_table.setItem(row, 2, status_item)
            self.proc_table.setItem(row, 3, QTableWidgetItem(path))

    def _build_startup_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        btn_row = QHBoxLayout()
        refresh_btn = QPushButton("🔄 Refresh")
        refresh_btn.setStyleSheet(BTN_STYLE)
        refresh_btn.clicked.connect(self._load_startup)
        info_lbl = QLabel("Startup entries from HKCU\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Run")
        info_lbl.setStyleSheet(f"color: {COLOR_TEXT_DIM}; font-size: 10px;")
        btn_row.addWidget(info_lbl)
        btn_row.addStretch()
        btn_row.addWidget(refresh_btn)
        layout.addLayout(btn_row)

        self.startup_table = QTableWidget(0, 2)
        self.startup_table.setHorizontalHeaderLabels(["Name", "Command / Path"])
        self.startup_table.setStyleSheet(TABLE_STYLE)
        self.startup_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.startup_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.startup_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.startup_table.verticalHeader().setVisible(False)
        layout.addWidget(self.startup_table)

        self._load_startup()
        return w

    def _load_startup(self):
        entries = []
        reg_key = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run"
        for root_key, label in [
            (winreg.HKEY_CURRENT_USER, "HKCU"),
            (winreg.HKEY_LOCAL_MACHINE, "HKLM"),
        ]:
            try:
                with winreg.OpenKey(root_key, reg_key) as key:
                    i = 0
                    while True:
                        try:
                            name, value, _ = winreg.EnumValue(key, i)
                            entries.append((f"[{label}] {name}", value))
                            i += 1
                        except OSError:
                            break
            except OSError:
                pass

        self.startup_table.setRowCount(len(entries))
        for row, (name, cmd) in enumerate(entries):
            self.startup_table.setItem(row, 0, QTableWidgetItem(name))
            self.startup_table.setItem(row, 1, QTableWidgetItem(cmd))

    def _build_file_inspector_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        layout.addWidget(_section_label("File Hash Calculator & Inspector"))

        pick_row = QHBoxLayout()
        self.file_path_edit = QLineEdit()
        self.file_path_edit.setPlaceholderText("Select a file…")
        self.file_path_edit.setReadOnly(True)
        self.file_path_edit.setStyleSheet(INPUT_STYLE)
        pick_btn = QPushButton("📂 Choose File")
        pick_btn.setStyleSheet(BTN_STYLE)
        pick_btn.clicked.connect(self._pick_file)
        pick_row.addWidget(self.file_path_edit, 1)
        pick_row.addWidget(pick_btn)
        layout.addLayout(pick_row)

        # Metadata display
        meta_frame = QFrame()
        meta_frame.setStyleSheet(CARD_STYLE)
        meta_layout = QVBoxLayout(meta_frame)
        meta_layout.setContentsMargins(14, 12, 14, 12)
        meta_layout.setSpacing(6)

        self.meta_labels: dict[str, QLabel] = {}
        for field in ("Name", "Size", "Extension", "Created", "Modified", "Accessed", "Attributes", "MD5", "SHA256"):
            row_layout = QHBoxLayout()
            key_lbl = QLabel(f"{field}:")
            key_lbl.setStyleSheet(f"color: {COLOR_TEXT_SECONDARY}; font-size: 11px; min-width: 80px;")
            val_lbl = QLabel("—")
            val_lbl.setStyleSheet(f"color: {COLOR_TEXT_PRIMARY}; font-size: 11px;")
            val_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            val_lbl.setWordWrap(True)
            row_layout.addWidget(key_lbl)
            row_layout.addWidget(val_lbl, 1)
            meta_layout.addLayout(row_layout)
            self.meta_labels[field] = val_lbl

        self.hash_progress_lbl = QLabel("")
        self.hash_progress_lbl.setStyleSheet(f"color: {COLOR_ACCENT_CYAN}; font-size: 11px;")
        meta_layout.addWidget(self.hash_progress_lbl)
        layout.addWidget(meta_frame)
        layout.addStretch()
        return w

    def _pick_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select File", "", "All Files (*)")
        if not path:
            return
        self.file_path_edit.setText(path)
        self._inspect_file(path)

    def _inspect_file(self, path: str):
        try:
            stat = os.stat(path)
            name = os.path.basename(path)
            size = stat.st_size
            ext = os.path.splitext(name)[1] or "(none)"
            created = datetime.fromtimestamp(stat.st_ctime).strftime("%Y-%m-%d %H:%M:%S")
            modified = datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
            accessed = datetime.fromtimestamp(stat.st_atime).strftime("%Y-%m-%d %H:%M:%S")
            attrs = []
            if os.access(path, os.R_OK):
                attrs.append("Readable")
            if os.access(path, os.W_OK):
                attrs.append("Writable")
            if os.access(path, os.X_OK):
                attrs.append("Executable")

            self.meta_labels["Name"].setText(name)
            self.meta_labels["Size"].setText(self._fmt_size(size))
            self.meta_labels["Extension"].setText(ext)
            self.meta_labels["Created"].setText(created)
            self.meta_labels["Modified"].setText(modified)
            self.meta_labels["Accessed"].setText(accessed)
            self.meta_labels["Attributes"].setText(", ".join(attrs) or "?")
            self.meta_labels["MD5"].setText("Computing…")
            self.meta_labels["SHA256"].setText("Computing…")
            self.hash_progress_lbl.setText("⏳ Calculating hashes…")

            self._hash_worker = HashWorker(path)
            self._hash_worker.result.connect(self._on_hash_done)
            self._hash_worker.start()
        except Exception as e:
            QMessageBox.warning(self, "Error", str(e))

    def _on_hash_done(self, md5: str, sha256: str, error: str):
        if error:
            self.hash_progress_lbl.setText(f"Error: {error}")
        else:
            self.meta_labels["MD5"].setText(md5)
            self.meta_labels["SHA256"].setText(sha256)
            self.hash_progress_lbl.setText("✅ Hash calculation complete.")

    def _fmt_size(self, size: int) -> str:
        for unit in ("B", "KB", "MB", "GB", "TB"):
            if size < 1024:
                return f"{size:.2f} {unit}"
            size /= 1024
        return f"{size:.2f} PB"

    def _build_security_checklist_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        layout.addWidget(_section_label("Security Checklist"))
        info = QLabel("Informational checks only. Results are best-effort and may not be fully accurate.")
        info.setStyleSheet(f"color: {COLOR_TEXT_DIM}; font-size: 10px;")
        info.setWordWrap(True)
        layout.addWidget(info)

        self.check_frame = QFrame()
        self.check_frame.setStyleSheet(CARD_STYLE)
        self.check_layout = QVBoxLayout(self.check_frame)
        self.check_layout.setContentsMargins(14, 12, 14, 12)
        self.check_layout.setSpacing(8)
        layout.addWidget(self.check_frame)

        refresh_btn = QPushButton("🔄 Run Checks")
        refresh_btn.setStyleSheet(BTN_STYLE)
        refresh_btn.clicked.connect(self._run_security_checks)
        layout.addWidget(refresh_btn)
        layout.addStretch()

        self._check_items: list[QLabel] = []
        self._run_security_checks()
        return w

    def _run_security_checks(self):
        # Clear
        while self.check_layout.count():
            item = self.check_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._check_items.clear()

        checks = [
            ("Windows Defender Service", self._check_defender),
            ("UAC Enabled", self._check_uac),
            ("Windows Firewall", self._check_firewall),
            ("Windows Update Service", self._check_wuauserv),
            ("No Obvious Keylogger Names in Processes", self._check_keyloggers),
            ("Auto-login Disabled", self._check_autologin),
        ]

        for name, fn in checks:
            try:
                ok, detail = fn()
            except Exception as e:
                ok, detail = None, f"Could not check: {e}"

            if ok is True:
                icon, color = "✅", COLOR_SUCCESS
            elif ok is False:
                icon, color = "⚠", COLOR_WARNING
            else:
                icon, color = "ℹ", COLOR_TEXT_DIM

            lbl = QLabel(f"{icon}  <b>{name}</b>  —  {detail}")
            lbl.setStyleSheet(f"color: {color}; font-size: 11px;")
            lbl.setWordWrap(True)
            self.check_layout.addWidget(lbl)

    def _check_defender(self):
        try:
            result = subprocess.run(
                ["sc", "query", "WinDefend"],
                capture_output=True, text=True, timeout=5
            )
            running = "RUNNING" in result.stdout
            return running, "Service is running" if running else "Service not running"
        except Exception as e:
            return None, str(e)

    def _check_uac(self):
        try:
            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System"
            ) as key:
                val, _ = winreg.QueryValueEx(key, "EnableLUA")
                return bool(val), f"EnableLUA = {val}"
        except Exception as e:
            return None, str(e)

    def _check_firewall(self):
        try:
            result = subprocess.run(
                ["netsh", "advfirewall", "show", "allprofiles", "state"],
                capture_output=True, text=True, timeout=5
            )
            on = "ON" in result.stdout.upper()
            return on, "Firewall ON for at least one profile" if on else "Firewall may be OFF"
        except Exception as e:
            return None, str(e)

    def _check_wuauserv(self):
        try:
            result = subprocess.run(
                ["sc", "query", "wuauserv"],
                capture_output=True, text=True, timeout=5
            )
            return None, "Service exists" if "wuauserv" in result.stdout else "Could not detect"
        except Exception as e:
            return None, str(e)

    def _check_keyloggers(self):
        import psutil as _psutil
        suspicious = ["keylogger", "ardamax", "revealer", "spyrix"]
        found = []
        for p in _psutil.process_iter(["name"]):
            try:
                name = (p.info.get("name") or "").lower()
                for s in suspicious:
                    if s in name:
                        found.append(p.info["name"])
            except Exception:
                pass
        if found:
            return False, f"Suspicious names found: {', '.join(found)}"
        return True, "No suspicious process names detected"

    def _check_autologin(self):
        try:
            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon"
            ) as key:
                try:
                    val, _ = winreg.QueryValueEx(key, "AutoAdminLogon")
                    if str(val) == "1":
                        return False, "Auto-login appears to be ENABLED"
                    return True, "Auto-login appears to be disabled"
                except FileNotFoundError:
                    return True, "AutoAdminLogon key not found (likely disabled)"
        except Exception as e:
            return None, str(e)

    def refresh(self):
        """Refresh security checklist."""
        self._run_security_checks()
