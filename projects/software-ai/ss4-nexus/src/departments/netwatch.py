"""
SS4 NEXUS - NETWATCH Department
Network utilities: adapter inspector, DNS resolver, ping diagnostics, traceroute, connections monitor.
"""

import socket
import subprocess
import psutil

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QLabel,
    QPushButton, QLineEdit, QTextEdit, QTableWidget,
    QTableWidgetItem, QHeaderView, QMessageBox
)

from src.core.constants import *


class SubprocessWorker(QThread):
    output_line = Signal(str)
    finished = Signal()

    def __init__(self, cmd: list):
        super().__init__()
        self.cmd = cmd
        self._process = None

    def run(self):
        try:
            self._process = subprocess.Popen(
                self.cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0
            )
            for line in self._process.stdout:
                self.output_line.emit(line.rstrip())
            self._process.wait()
        except Exception as e:
            self.output_line.emit(f"Error executing command: {e}")
        self.finished.emit()

    def stop(self):
        if self._process:
            try:
                self._process.terminate()
            except Exception:
                pass


class NetWatchWidget(QWidget):
    """NETWATCH Department: Network Intelligence & Diagnostics."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._worker = None
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        header = QHBoxLayout()
        title = QLabel("NETWATCH")
        title.setStyleSheet(f"color: {ACCENT_CYAN}; font-size: 18px; font-weight: 700; letter-spacing: 1px;")
        desc = QLabel("Offline local network adapters, socket monitors, on-demand ping & route diagnostics")
        desc.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px; margin-left: 8px;")
        header.addWidget(title)
        header.addWidget(desc)
        header.addStretch()
        layout.addLayout(header)

        # Privacy notice
        privacy = QLabel("🛡 Privacy Guarantee: No telemetry or automatic background network requests. All actions are initiated on-demand.")
        privacy.setStyleSheet(f"color: {TEXT_DIM}; font-size: 11px;")
        layout.addWidget(privacy)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_adapters_tab(), "Network Adapters")
        self.tabs.addTab(self._build_ping_tab(), "Ping Tool")
        self.tabs.addTab(self._build_dns_tab(), "DNS Lookup")
        self.tabs.addTab(self._build_tracert_tab(), "Traceroute")
        self.tabs.addTab(self._build_connections_tab(), "Active Sockets")
        layout.addWidget(self.tabs)

    # ── TAB 1: Adapters ──────────────────────────────────────────────
    def _build_adapters_tab(self) -> QWidget:
        tab = QWidget()
        l = QVBoxLayout(tab)

        bar = QHBoxLayout()
        btn_refresh = QPushButton("🔄 Refresh Adapters")
        btn_refresh.clicked.connect(self._refresh_adapters)
        bar.addWidget(QLabel("Physical & Virtual Network Interfaces:"))
        bar.addStretch()
        bar.addWidget(btn_refresh)
        l.addLayout(bar)

        self.adapters_table = QTableWidget(0, 5)
        self.adapters_table.setHorizontalHeaderLabels(["Interface Name", "Status", "Speed (Mbps)", "IP Address", "MAC Address"])
        self.adapters_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        l.addWidget(self.adapters_table)
        self._refresh_adapters()
        return tab

    def _refresh_adapters(self):
        self.adapters_table.setRowCount(0)
        stats = psutil.net_if_stats()
        addrs = psutil.net_if_addrs()

        row = 0
        for iface_name, addr_list in addrs.items():
            stat = stats.get(iface_name)
            is_up = "UP" if (stat and stat.isup) else "DOWN"
            speed = f"{stat.speed} Mbps" if stat else "Unknown"

            ipv4 = ""
            mac = ""
            for a in addr_list:
                if a.family == socket.AF_INET:
                    ipv4 = a.address
                elif getattr(psutil, "AF_LINK", None) and a.family == psutil.AF_LINK:
                    mac = a.address

            self.adapters_table.insertRow(row)
            self.adapters_table.setItem(row, 0, QTableWidgetItem(iface_name))
            st_item = QTableWidgetItem(is_up)
            if is_up == "UP":
                st_item.setForeground(Qt.green)
            else:
                st_item.setForeground(Qt.gray)
            self.adapters_table.setItem(row, 1, st_item)
            self.adapters_table.setItem(row, 2, QTableWidgetItem(speed))
            self.adapters_table.setItem(row, 3, QTableWidgetItem(ipv4 or "—"))
            self.adapters_table.setItem(row, 4, QTableWidgetItem(mac or "—"))
            row += 1

    # ── TAB 2: Ping ──────────────────────────────────────────────────
    def _build_ping_tab(self) -> QWidget:
        tab = QWidget()
        l = QVBoxLayout(tab)

        top = QHBoxLayout()
        self.ping_host = QLineEdit("127.0.0.1")
        self.ping_host.setPlaceholderText("Hostname or IP address (e.g. 1.1.1.1 or localhost)...")
        btn_ping = QPushButton("Send Ping (ICMP)")
        btn_ping.setStyleSheet(f"background-color: {ACCENT_CYAN}22; color: {ACCENT_CYAN}; border: 1px solid {ACCENT_CYAN};")
        btn_ping.clicked.connect(self._start_ping)
        btn_stop = QPushButton("Stop")
        btn_stop.clicked.connect(self._stop_worker)

        top.addWidget(QLabel("Target:"))
        top.addWidget(self.ping_host, 1)
        top.addWidget(btn_ping)
        top.addWidget(btn_stop)
        l.addLayout(top)

        self.ping_output = QTextEdit()
        self.ping_output.setReadOnly(True)
        self.ping_output.setFont(QFont("Consolas", 10))
        l.addWidget(self.ping_output)
        return tab

    def _start_ping(self):
        target = self.ping_host.text().strip()
        if not target:
            return
        self.ping_output.clear()
        self.ping_output.append(f"Starting Ping to {target}...\n")
        cmd = ["ping", "-n", "4", target]
        self._run_cmd(cmd, self.ping_output)

    # ── TAB 3: DNS Lookup ────────────────────────────────────────────
    def _build_dns_tab(self) -> QWidget:
        tab = QWidget()
        l = QVBoxLayout(tab)

        top = QHBoxLayout()
        self.dns_host = QLineEdit("localhost")
        self.dns_host.setPlaceholderText("Domain name to resolve (e.g. localhost, example.com)...")
        btn_dns = QPushButton("Resolve DNS")
        btn_dns.setStyleSheet(f"background-color: {ACCENT_CYAN}22; color: {ACCENT_CYAN}; border: 1px solid {ACCENT_CYAN};")
        btn_dns.clicked.connect(self._resolve_dns)

        top.addWidget(QLabel("Host:"))
        top.addWidget(self.dns_host, 1)
        top.addWidget(btn_dns)
        l.addLayout(top)

        self.dns_output = QTextEdit()
        self.dns_output.setReadOnly(True)
        self.dns_output.setFont(QFont("Consolas", 10))
        l.addWidget(self.dns_output)
        return tab

    def _resolve_dns(self):
        h = self.dns_host.text().strip()
        if not h:
            return
        self.dns_output.clear()
        try:
            canonical, aliases, addrs = socket.gethostbyname_ex(h)
            out = f"Canonical Host: {canonical}\n"
            out += f"Aliases:        {', '.join(aliases) if aliases else 'None'}\n"
            out += "IP Addresses:\n"
            for ip in addrs:
                out += f"  - {ip}\n"
            self.dns_output.setText(out)
        except Exception as e:
            self.dns_output.setText(f"DNS Resolution Failed: {e}")

    # ── TAB 4: Traceroute ────────────────────────────────────────────
    def _build_tracert_tab(self) -> QWidget:
        tab = QWidget()
        l = QVBoxLayout(tab)

        top = QHBoxLayout()
        self.trace_host = QLineEdit("127.0.0.1")
        self.trace_host.setPlaceholderText("Hostname or IP...")
        btn_trace = QPushButton("Start Traceroute")
        btn_trace.setStyleSheet(f"background-color: {ACCENT_CYAN}22; color: {ACCENT_CYAN}; border: 1px solid {ACCENT_CYAN};")
        btn_trace.clicked.connect(self._start_tracert)
        btn_stop = QPushButton("Stop")
        btn_stop.clicked.connect(self._stop_worker)

        top.addWidget(QLabel("Target:"))
        top.addWidget(self.trace_host, 1)
        top.addWidget(btn_trace)
        top.addWidget(btn_stop)
        l.addLayout(top)

        self.trace_output = QTextEdit()
        self.trace_output.setReadOnly(True)
        self.trace_output.setFont(QFont("Consolas", 10))
        l.addWidget(self.trace_output)
        return tab

    def _start_tracert(self):
        target = self.trace_host.text().strip()
        if not target:
            return
        self.trace_output.clear()
        self.trace_output.append(f"Tracing route to {target} (max 15 hops)...\n")
        cmd = ["tracert", "-h", "15", target]
        self._run_cmd(cmd, self.trace_output)

    # ── TAB 5: Connections ───────────────────────────────────────────
    def _build_connections_tab(self) -> QWidget:
        tab = QWidget()
        l = QVBoxLayout(tab)

        bar = QHBoxLayout()
        btn_ref = QPushButton("🔄 Refresh Connections")
        btn_ref.clicked.connect(self._refresh_connections)
        bar.addWidget(QLabel("Active TCP / UDP Socket Endpoints:"))
        bar.addStretch()
        bar.addWidget(btn_ref)
        l.addLayout(bar)

        self.conn_table = QTableWidget(0, 5)
        self.conn_table.setHorizontalHeaderLabels(["Protocol", "Local Address", "Remote Address", "Status", "PID"])
        self.conn_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        l.addWidget(self.conn_table)
        self._refresh_connections()
        return tab

    def _refresh_connections(self):
        self.conn_table.setRowCount(0)
        try:
            conns = psutil.net_connections(kind="inet")
            for i, c in enumerate(conns[:150]):
                proto = "TCP" if c.type == socket.SOCK_STREAM else "UDP"
                laddr = f"{c.laddr.ip}:{c.laddr.port}" if c.laddr else "—"
                raddr = f"{c.raddr.ip}:{c.raddr.port}" if c.raddr else "—"
                status = c.status or "—"
                pid = str(c.pid) if c.pid else "—"

                self.conn_table.insertRow(i)
                self.conn_table.setItem(i, 0, QTableWidgetItem(proto))
                self.conn_table.setItem(i, 1, QTableWidgetItem(laddr))
                self.conn_table.setItem(i, 2, QTableWidgetItem(raddr))
                self.conn_table.setItem(i, 3, QTableWidgetItem(status))
                self.conn_table.setItem(i, 4, QTableWidgetItem(pid))
        except (psutil.AccessDenied, PermissionError):
            self.conn_table.insertRow(0)
            self.conn_table.setItem(0, 1, QTableWidgetItem("Permission denied. Run with elevated privileges for full socket inspection."))

    # ── Helper for async subprocess ──────────────────────────────────
    def _run_cmd(self, cmd: list, target_widget: QTextEdit):
        self._stop_worker()
        self._worker = SubprocessWorker(cmd)
        self._worker.output_line.connect(target_widget.append)
        self._worker.start()

    def _stop_worker(self):
        if self._worker and self._worker.isRunning():
            self._worker.stop()
            self._worker.wait()
