"""
SS4 NEXUS - DATA LAB Department
Data inspection and transformation: CSV viewer/stats, JSON validator/tree, XML inspector, format converter.
"""

import os
import csv
import json
import xml.etree.ElementTree as ET

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QLabel,
    QPushButton, QLineEdit, QTableWidget, QTableWidgetItem,
    QHeaderView, QTextEdit, QFileDialog, QMessageBox, QTreeWidget,
    QTreeWidgetItem, QComboBox, QSplitter
)

from src.core.constants import *


class DataLabWidget(QWidget):
    """DATA LAB Department: Data Inspection & Transformation Suite."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._raw_csv_rows = []
        self._csv_headers = []
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        header = QHBoxLayout()
        title = QLabel("DATA LAB")
        title.setStyleSheet(f"color: {ACCENT_CYAN}; font-size: 18px; font-weight: 700; letter-spacing: 1px;")
        desc = QLabel("Offline CSV inspection, statistical summaries, JSON/XML parsing & schema conversion")
        desc.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px; margin-left: 8px;")
        header.addWidget(title)
        header.addWidget(desc)
        header.addStretch()
        layout.addLayout(header)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_csv_tab(), "CSV Inspector")
        self.tabs.addTab(self._build_json_tab(), "JSON Viewer")
        self.tabs.addTab(self._build_xml_tab(), "XML Hierarchy")
        self.tabs.addTab(self._build_converter_tab(), "Data Converter")
        layout.addWidget(self.tabs)

    # ── TAB 1: CSV Inspector ─────────────────────────────────────────
    def _build_csv_tab(self) -> QWidget:
        tab = QWidget()
        l = QVBoxLayout(tab)

        bar = QHBoxLayout()
        btn_open = QPushButton("📂 Open CSV File...")
        btn_open.setStyleSheet(f"background-color: {ACCENT_CYAN}22; color: {ACCENT_CYAN}; border: 1px solid {ACCENT_CYAN};")
        btn_open.clicked.connect(self._open_csv_file)

        self.csv_filter = QLineEdit()
        self.csv_filter.setPlaceholderText("Filter rows by search query...")
        self.csv_filter.textChanged.connect(self._filter_csv_rows)

        btn_stats = QPushButton("Column Statistics")
        btn_stats.clicked.connect(self._show_column_stats)

        bar.addWidget(btn_open)
        bar.addWidget(QLabel("Search:"))
        bar.addWidget(self.csv_filter, 1)
        bar.addWidget(btn_stats)
        l.addLayout(bar)

        self.csv_info_lbl = QLabel("No CSV loaded.")
        self.csv_info_lbl.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 11px;")
        l.addWidget(self.csv_info_lbl)

        self.csv_table = QTableWidget()
        self.csv_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        l.addWidget(self.csv_table)
        return tab

    def _open_csv_file(self):
        f, _ = QFileDialog.getOpenFileName(self, "Open CSV File", "", "CSV Files (*.csv);;All Files (*)")
        if not f:
            return

        try:
            with open(f, "r", encoding="utf-8", errors="replace") as fh:
                reader = csv.reader(fh)
                rows = list(reader)

            if not rows:
                QMessageBox.warning(self, "Empty CSV", "The selected file is empty.")
                return

            self._csv_headers = rows[0]
            self._raw_csv_rows = rows[1:]

            self.csv_info_lbl.setText(f"File: {os.path.basename(f)} | Total Columns: {len(self._csv_headers)} | Total Data Rows: {len(self._raw_csv_rows)}")
            self._render_csv_table(self._raw_csv_rows)
        except Exception as e:
            QMessageBox.critical(self, "Error Reading CSV", str(e))

    def _render_csv_table(self, rows_to_display: list):
        self.csv_table.clear()
        self.csv_table.setColumnCount(len(self._csv_headers))
        self.csv_table.setHorizontalHeaderLabels(self._csv_headers)
        self.csv_table.setRowCount(len(rows_to_display))

        for r_idx, row in enumerate(rows_to_display):
            for c_idx, val in enumerate(row):
                if c_idx < len(self._csv_headers):
                    self.csv_table.setItem(r_idx, c_idx, QTableWidgetItem(val))

    def _filter_csv_rows(self, query: str):
        query = query.strip().lower()
        if not query:
            self._render_csv_table(self._raw_csv_rows)
            return

        filtered = [
            row for row in self._raw_csv_rows
            if any(query in str(c).lower() for c in row)
        ]
        self._render_csv_table(filtered)

    def _show_column_stats(self):
        if not self._raw_csv_rows:
            return

        stats_lines = []
        for col_idx, header in enumerate(self._csv_headers):
            values = [row[col_idx] for row in self._raw_csv_rows if col_idx < len(row)]
            unique_count = len(set(values))
            numeric_vals = []
            for v in values:
                try:
                    numeric_vals.append(float(v))
                except ValueError:
                    pass

            stats_lines.append(f"Column: [{header}]")
            stats_lines.append(f"  - Total Values: {len(values)}")
            stats_lines.append(f"  - Unique Count: {unique_count}")
            if numeric_vals:
                avg = sum(numeric_vals) / len(numeric_vals)
                stats_lines.append(f"  - Numeric: Min={min(numeric_vals):.2f}, Max={max(numeric_vals):.2f}, Avg={avg:.2f}")
            stats_lines.append("")

        QMessageBox.information(self, "Column Statistics", "\n".join(stats_lines[:40]))

    # ── TAB 2: JSON Viewer ───────────────────────────────────────────
    def _build_json_tab(self) -> QWidget:
        tab = QWidget()
        l = QVBoxLayout(tab)

        bar = QHBoxLayout()
        btn_open = QPushButton("📂 Open JSON...")
        btn_open.setStyleSheet(f"background-color: {ACCENT_CYAN}22; color: {ACCENT_CYAN}; border: 1px solid {ACCENT_CYAN};")
        btn_open.clicked.connect(self._open_json_file)
        btn_val = QPushButton("Validate & Beautify")
        btn_val.clicked.connect(self._format_json)

        bar.addWidget(btn_open)
        bar.addWidget(btn_val)
        bar.addStretch()
        l.addLayout(bar)

        self.json_edit = QTextEdit()
        self.json_edit.setFont(QFont("Consolas", 10))
        self.json_edit.setPlaceholderText("Paste or open JSON data here...")
        l.addWidget(self.json_edit)
        return tab

    def _open_json_file(self):
        f, _ = QFileDialog.getOpenFileName(self, "Open JSON File", "", "JSON Files (*.json);;All Files (*)")
        if f:
            try:
                with open(f, "r", encoding="utf-8") as fh:
                    data = json.load(fh)
                self.json_edit.setText(json.dumps(data, indent=2))
            except Exception as e:
                QMessageBox.critical(self, "JSON Error", str(e))

    def _format_json(self):
        txt = self.json_edit.toPlainText().strip()
        if not txt:
            return
        try:
            data = json.loads(txt)
            self.json_edit.setText(json.dumps(data, indent=2))
            QMessageBox.information(self, "Valid JSON", "JSON is valid and formatted.")
        except Exception as e:
            QMessageBox.critical(self, "Invalid JSON", str(e))

    # ── TAB 3: XML Viewer ────────────────────────────────────────────
    def _build_xml_tab(self) -> QWidget:
        tab = QWidget()
        l = QVBoxLayout(tab)

        bar = QHBoxLayout()
        btn_open = QPushButton("📂 Open XML...")
        btn_open.setStyleSheet(f"background-color: {ACCENT_CYAN}22; color: {ACCENT_CYAN}; border: 1px solid {ACCENT_CYAN};")
        btn_open.clicked.connect(self._open_xml_file)
        bar.addWidget(btn_open)
        bar.addStretch()
        l.addLayout(bar)

        self.xml_tree = QTreeWidget()
        self.xml_tree.setHeaderLabels(["Element Tag", "Attributes", "Text Value"])
        self.xml_tree.header().setSectionResizeMode(QHeaderView.Stretch)
        l.addWidget(self.xml_tree)
        return tab

    def _open_xml_file(self):
        f, _ = QFileDialog.getOpenFileName(self, "Open XML File", "", "XML Files (*.xml);;All Files (*)")
        if not f:
            return
        try:
            tree = ET.parse(f)
            root = tree.getroot()
            self.xml_tree.clear()
            self._add_xml_node(root, self.xml_tree)
            self.xml_tree.expandAll()
        except Exception as e:
            QMessageBox.critical(self, "XML Error", str(e))

    def _add_xml_node(self, elem: ET.Element, parent):
        attrs = ", ".join(f"{k}={v}" for k, v in elem.attrib.items())
        text = (elem.text or "").strip()
        item = QTreeWidgetItem(parent, [elem.tag, attrs, text])
        for child in elem:
            self._add_xml_node(child, item)

    # ── TAB 4: Converter ─────────────────────────────────────────────
    def _build_converter_tab(self) -> QWidget:
        tab = QWidget()
        l = QVBoxLayout(tab)

        bar = QHBoxLayout()
        self.conv_mode = QComboBox()
        self.conv_mode.addItems(["CSV to JSON", "JSON to CSV", "CSV to TSV"])
        btn_convert = QPushButton("Convert Input")
        btn_convert.setStyleSheet(f"background-color: {ACCENT_CYAN}22; color: {ACCENT_CYAN}; border: 1px solid {ACCENT_CYAN};")
        btn_convert.clicked.connect(self._convert_data)
        btn_save = QPushButton("Save Converted File...")
        btn_save.clicked.connect(self._save_converted)

        bar.addWidget(QLabel("Mode:"))
        bar.addWidget(self.conv_mode)
        bar.addWidget(btn_convert)
        bar.addWidget(btn_save)
        bar.addStretch()
        l.addLayout(bar)

        split = QSplitter(Qt.Horizontal)
        self.conv_input = QTextEdit()
        self.conv_input.setPlaceholderText("Source data...")
        self.conv_output = QTextEdit()
        self.conv_output.setPlaceholderText("Converted output...")
        split.addWidget(self.conv_input)
        split.addWidget(self.conv_output)
        l.addWidget(split)
        return tab

    def _convert_data(self):
        txt = self.conv_input.toPlainText().strip()
        if not txt:
            return
        mode = self.conv_mode.currentText()

        try:
            if mode == "CSV to JSON":
                import io
                f = io.StringIO(txt)
                reader = csv.DictReader(f)
                out = json.dumps(list(reader), indent=2)
                self.conv_output.setText(out)
            elif mode == "JSON to CSV":
                data = json.loads(txt)
                if not isinstance(data, list) or not data:
                    self.conv_output.setText("JSON must be a list of objects.")
                    return
                import io
                f = io.StringIO()
                writer = csv.DictWriter(f, fieldnames=data[0].keys())
                writer.writeheader()
                writer.writerows(data)
                self.conv_output.setText(f.getvalue())
            elif mode == "CSV to TSV":
                import io
                f = io.StringIO(txt)
                reader = csv.reader(f)
                out_f = io.StringIO()
                writer = csv.writer(out_f, delimiter="\t")
                for r in reader:
                    writer.writerow(r)
                self.conv_output.setText(out_f.getvalue())
        except Exception as e:
            QMessageBox.critical(self, "Conversion Error", str(e))

    def _save_converted(self):
        txt = self.conv_output.toPlainText()
        if not txt:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save Converted Data", "converted_data.txt")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(txt)
            QMessageBox.information(self, "Saved", f"File saved to:\n{path}")
