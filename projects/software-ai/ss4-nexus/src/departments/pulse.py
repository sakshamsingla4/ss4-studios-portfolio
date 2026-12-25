"""
SS4 NEXUS - PULSE Department
Real-time system monitoring: CPU, RAM, Disk, Network, Processes.
"""

import psutil
import time
from datetime import datetime

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont, QColor
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QProgressBar,
    QTableWidget, QTableWidgetItem, QHeaderView, QFrame, QSizePolicy, QScrollArea
)

from src.core.constants import (
    COLOR_BG_DEEP, COLOR_BG_PANEL, COLOR_BG_CARD,
    COLOR_ACCENT_CYAN, COLOR_TEXT_PRIMARY, COLOR_TEXT_SECONDARY,
    COLOR_TEXT_DIM, COLOR_BORDER, COLOR_SUCCESS, COLOR_WARNING, COLOR_DANGER
)


PROGRESS_STYLE = f"""
    QProgressBar {{
        background: {COLOR_BG_DEEP};
        border: 1px solid {COLOR_BORDER};
        border-radius: 5px;
        height: 14px;
        text-align: center;
        color: {COLOR_TEXT_PRIMARY};
        font-size: 10px;
    }}
    QProgressBar::chunk {{
        border-radius: 4px;
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
            stop:0 #0055aa, stop:1 {COLOR_ACCENT_CYAN});
    }}
"""

CARD_STYLE = f"""
    QFrame {{
        background: {COLOR_BG_CARD};
        border: 1px solid {COLOR_BORDER};
        border-radius: 10px;
    }}
"""

TABLE_STYLE = f"""
    QTableWidget {{
        background: {COLOR_BG_CARD};
        border: 1px solid {COLOR_BORDER};
        border-radius: 8px;
        color: {COLOR_TEXT_PRIMARY};
        font-size: 11px;
        gridline-color: {COLOR_BORDER};
        selection-background-color: #162540;
    }}
    QHeaderView::section {{
        background: {COLOR_BG_PANEL};
        color: {COLOR_ACCENT_CYAN};
        border: none;
        border-bottom: 1px solid {COLOR_BORDER};
        padding: 6px;
        font-size: 11px;
        font-weight: 600;
    }}
    QTableWidget::item {{ padding: 4px 8px; }}
    QTableWidget::item:selected {{ background: #162540; color: {COLOR_ACCENT_CYAN}; }}
"""


def _section_label(text: str) -> QLabel:
    lbl = QLabel(text.upper())
    lbl.setStyleSheet(f"color: {COLOR_ACCENT_CYAN}; font-weight: 700; font-size: 13px;")
    lbl.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
    return lbl


class MetricRow(QFrame):
    """A labeled progress bar row for a single metric."""

    def __init__(self, label: str, parent=None):
        super().__init__(parent)
        self.setStyleSheet("QFrame { background: transparent; border: none; }")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        self.name_lbl = QLabel(label)
        self.name_lbl.setFixedWidth(90)
        self.name_lbl.setStyleSheet(f"color: {COLOR_TEXT_SECONDARY}; font-size: 11px;")

        self.bar = QProgressBar()
        self.bar.setStyleSheet(PROGRESS_STYLE)
        self.bar.setRange(0, 100)
        self.bar.setFixedHeight(16)

        self.val_lbl = QLabel("--")
        self.val_lbl.setFixedWidth(80)
        self.val_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.val_lbl.setStyleSheet(f"color: {COLOR_TEXT_PRIMARY}; font-size: 11px; font-weight: 600;")

        layout.addWidget(self.name_lbl)
        layout.addWidget(self.bar, 1)
        layout.addWidget(self.val_lbl)

    def update(self, pct: float, detail: str = ""):
        self.bar.setValue(int(pct))
        self.val_lbl.setText(detail if detail else f"{pct:.1f}%")


class PulseWidget(QWidget):
    """
    PULSE - Real-time system performance monitoring.
    Tracks CPU, RAM, disk, network, uptime, and top processes.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._boot_time = psutil.boot_time()
        self._prev_net = psutil.net_io_counters()
        self._prev_net_time = time.time()
        self._setup_ui()
        self._setup_timer()

    # ------------------------------------------------------------------ UI --

    def _setup_ui(self):
        self.setStyleSheet(f"background: {COLOR_BG_DEEP}; color: {COLOR_TEXT_PRIMARY};")
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(16)

        # Title
        root.addWidget(_section_label("⚡ PULSE — System Monitor"))

        # Top metrics
        metrics_frame = QFrame()
        metrics_frame.setStyleSheet(CARD_STYLE)
        metrics_layout = QVBoxLayout(metrics_frame)
        metrics_layout.setContentsMargins(16, 14, 16, 14)
        metrics_layout.setSpacing(10)

        self.cpu_row = MetricRow("CPU")
        self.ram_row = MetricRow("RAM")
        self.disk_row = MetricRow("Disk C:")
        self.net_up_row = MetricRow("Net Upload")
        self.net_dn_row = MetricRow("Net Download")
        self.uptime_lbl = QLabel("Uptime: —")
        self.uptime_lbl.setStyleSheet(f"color: {COLOR_TEXT_SECONDARY}; font-size: 11px;")

        for w in (self.cpu_row, self.ram_row, self.disk_row, self.net_up_row, self.net_dn_row):
            metrics_layout.addWidget(w)
        metrics_layout.addWidget(self.uptime_lbl)
        root.addWidget(metrics_frame)

        # CPU cores
        root.addWidget(_section_label("CPU Cores"))
        self.core_frame = QFrame()
        self.core_frame.setStyleSheet(CARD_STYLE)
        self.core_layout = QVBoxLayout(self.core_frame)
        self.core_layout.setContentsMargins(14, 10, 14, 10)
        self.core_layout.setSpacing(6)
        self.core_rows: list[MetricRow] = []
        try:
            count = psutil.cpu_count(logical=True) or 1
            for i in range(min(count, 16)):
                r = MetricRow(f"Core {i}")
                self.core_rows.append(r)
                self.core_layout.addWidget(r)
        except Exception:
            pass
        root.addWidget(self.core_frame)

        # Process table
        root.addWidget(_section_label("Top Processes (by CPU%)"))
        self.proc_table = self._build_process_table()
        root.addWidget(self.proc_table)

    def _build_process_table(self) -> QTableWidget:
        tbl = QTableWidget(0, 4)
        tbl.setHorizontalHeaderLabels(["Name", "PID", "CPU %", "Memory MB"])
        tbl.setStyleSheet(TABLE_STYLE)
        tbl.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col in (1, 2, 3):
            tbl.horizontalHeader().setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        tbl.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        tbl.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        tbl.verticalHeader().setVisible(False)
        tbl.setAlternatingRowColors(False)
        tbl.setMinimumHeight(220)
        return tbl

    # ---------------------------------------------------------- Data refresh --

    def _setup_timer(self):
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.refresh)
        self._timer.start(2000)
        self.refresh()

    def refresh(self):
        """Refresh all system metrics."""
        try:
            # CPU
            cpu_pct = psutil.cpu_percent(interval=None)
            self.cpu_row.update(cpu_pct, f"{cpu_pct:.1f}%")

            # Per-core
            per_core = psutil.cpu_percent(percpu=True)
            for i, row in enumerate(self.core_rows):
                if i < len(per_core):
                    row.update(per_core[i], f"{per_core[i]:.1f}%")

            # RAM
            vm = psutil.virtual_memory()
            self.ram_row.update(vm.percent, f"{vm.used // (1024**2)} / {vm.total // (1024**2)} MB")

            # Disk
            try:
                du = psutil.disk_usage("C:/")
                self.disk_row.update(du.percent, f"{du.used // (1024**3):.1f} / {du.total // (1024**3):.1f} GB")
            except Exception:
                pass

            # Network
            cur_net = psutil.net_io_counters()
            cur_time = time.time()
            elapsed = cur_time - self._prev_net_time
            if elapsed > 0:
                up_rate = (cur_net.bytes_sent - self._prev_net.bytes_sent) / elapsed
                dn_rate = (cur_net.bytes_recv - self._prev_net.bytes_recv) / elapsed
                self.net_up_row.update(min(up_rate / 1_000_000 * 10, 100), self._fmt_rate(up_rate))
                self.net_dn_row.update(min(dn_rate / 1_000_000 * 10, 100), self._fmt_rate(dn_rate))
            self._prev_net = cur_net
            self._prev_net_time = cur_time

            # Uptime
            elapsed_up = time.time() - self._boot_time
            h = int(elapsed_up // 3600)
            m = int((elapsed_up % 3600) // 60)
            s = int(elapsed_up % 60)
            self.uptime_lbl.setText(f"Uptime: {h}h {m}m {s}s")

            # Processes
            self._refresh_processes()

        except Exception:
            pass

    def _fmt_rate(self, bps: float) -> str:
        if bps >= 1_000_000:
            return f"{bps / 1_000_000:.1f} MB/s"
        elif bps >= 1000:
            return f"{bps / 1000:.1f} KB/s"
        return f"{bps:.0f} B/s"

    def _refresh_processes(self):
        try:
            procs = []
            for p in psutil.process_iter(["pid", "name", "cpu_percent", "memory_info"]):
                try:
                    info = p.info
                    mem_mb = info["memory_info"].rss / (1024 * 1024) if info["memory_info"] else 0
                    procs.append((info["name"] or "?", info["pid"], info["cpu_percent"] or 0.0, mem_mb))
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass

            procs.sort(key=lambda x: x[2], reverse=True)
            top = procs[:15]

            self.proc_table.setRowCount(len(top))
            for row, (name, pid, cpu, mem) in enumerate(top):
                self.proc_table.setItem(row, 0, QTableWidgetItem(name))
                self.proc_table.setItem(row, 1, QTableWidgetItem(str(pid)))

                cpu_item = QTableWidgetItem(f"{cpu:.1f}")
                if cpu > 50:
                    cpu_item.setForeground(QColor(COLOR_DANGER))
                elif cpu > 20:
                    cpu_item.setForeground(QColor(COLOR_WARNING))
                else:
                    cpu_item.setForeground(QColor(COLOR_SUCCESS))
                self.proc_table.setItem(row, 2, cpu_item)

                self.proc_table.setItem(row, 3, QTableWidgetItem(f"{mem:.1f}"))
        except Exception:
            pass
