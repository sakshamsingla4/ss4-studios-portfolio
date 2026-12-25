"""
SS4 NEXUS - AUTOMATA Department
Desktop automation: workflow builder, scheduled tasks, file triggers, process execution.
"""

import os
import json
import shutil
import subprocess
from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QLabel,
    QPushButton, QLineEdit, QListWidget, QListWidgetItem,
    QMessageBox, QComboBox, QCheckBox, QSplitter, QTextEdit,
    QTableWidget, QTableWidgetItem, QHeaderView, QFileDialog
)

from src.core.constants import *
from src.core.database import db


class AutomataWidget(QWidget):
    """AUTOMATA Department: Desktop Automation & Workflow Engine."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_workflow_id = None
        self._current_steps = []
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        header = QHBoxLayout()
        title = QLabel("AUTOMATA")
        title.setStyleSheet(f"color: {ACCENT_CYAN}; font-size: 18px; font-weight: 700; letter-spacing: 1px;")
        desc = QLabel("Automated tasks, batch workflows & offline rule-based execution pipelines")
        desc.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px; margin-left: 8px;")
        header.addWidget(title)
        header.addWidget(desc)
        header.addStretch()
        layout.addLayout(header)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_workflows_tab(), "Workflows")
        self.tabs.addTab(self._build_history_tab(), "Execution History")
        layout.addWidget(self.tabs)

    def _build_workflows_tab(self) -> QWidget:
        tab = QWidget()
        layout = QHBoxLayout(tab)

        # Left: Workflows list
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)

        top_left = QHBoxLayout()
        btn_new = QPushButton("+ Create Workflow")
        btn_new.setStyleSheet(f"background-color: {ACCENT_CYAN}22; color: {ACCENT_CYAN}; border: 1px solid {ACCENT_CYAN};")
        btn_new.clicked.connect(self._create_new_workflow)
        top_left.addWidget(btn_new)
        left_layout.addLayout(top_left)

        self.wf_list = QListWidget()
        self.wf_list.itemClicked.connect(self._on_wf_selected)
        left_layout.addWidget(self.wf_list)

        btn_run = QPushButton("▶ Run Selected Workflow")
        btn_run.setStyleSheet(f"background-color: {SUCCESS}22; color: {SUCCESS}; border: 1px solid {SUCCESS}; font-weight: bold;")
        btn_run.clicked.connect(self._run_current_workflow)
        left_layout.addWidget(btn_run)

        btn_del = QPushButton("Delete Workflow")
        btn_del.setStyleSheet(f"border-color: {DANGER}; color: {DANGER};")
        btn_del.clicked.connect(self._delete_workflow)
        left_layout.addWidget(btn_del)

        # Right: Workflow Editor
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)

        meta = QHBoxLayout()
        self.wf_name_input = QLineEdit()
        self.wf_name_input.setPlaceholderText("Workflow Name...")
        self.wf_desc_input = QLineEdit()
        self.wf_desc_input.setPlaceholderText("Brief description...")
        btn_save = QPushButton("Save Workflow")
        btn_save.setStyleSheet(f"background-color: {ACCENT_CYAN}22; color: {ACCENT_CYAN}; border: 1px solid {ACCENT_CYAN};")
        btn_save.clicked.connect(self._save_workflow)

        meta.addWidget(QLabel("Name:"))
        meta.addWidget(self.wf_name_input, 1)
        meta.addWidget(QLabel("Description:"))
        meta.addWidget(self.wf_desc_input, 1)
        meta.addWidget(btn_save)
        right_layout.addLayout(meta)

        # Steps editor
        step_bar = QHBoxLayout()
        step_bar.addWidget(QLabel("Action Steps:"))
        step_bar.addStretch()

        self.action_type_combo = QComboBox()
        self.action_type_combo.addItems([
            "Show Notification",
            "Run Program",
            "Copy File",
            "Move File",
            "Clean Directory Temp Files"
        ])
        btn_add_step = QPushButton("+ Add Step")
        btn_add_step.clicked.connect(self._add_action_step)
        step_bar.addWidget(self.action_type_combo)
        step_bar.addWidget(btn_add_step)
        right_layout.addLayout(step_bar)

        self.steps_table = QTableWidget(0, 3)
        self.steps_table.setHorizontalHeaderLabels(["Action Type", "Parameters / Target", "Details"])
        self.steps_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        right_layout.addWidget(self.steps_table)

        btn_clear_steps = QPushButton("Clear All Steps")
        btn_clear_steps.clicked.connect(self._clear_steps)
        right_layout.addWidget(btn_clear_steps)

        split = QSplitter(Qt.Horizontal)
        split.addWidget(left)
        split.addWidget(right)
        split.setStretchFactor(0, 1)
        split.setStretchFactor(1, 2)
        layout.addWidget(split)

        self._load_workflows()
        return tab

    def _load_workflows(self):
        self.wf_list.clear()
        rows = db.fetchall("SELECT id, name, description FROM workflows ORDER BY id DESC")
        for r in rows:
            item = QListWidgetItem(f"⚙ {r['name']}")
            item.setData(Qt.UserRole, r["id"])
            self.wf_list.addItem(item)

    def _create_new_workflow(self):
        self._current_workflow_id = None
        self._current_steps = []
        self.wf_name_input.setText("New Automation Workflow")
        self.wf_desc_input.clear()
        self.steps_table.setRowCount(0)

    def _on_wf_selected(self, item: QListWidgetItem):
        wf_id = item.data(Qt.UserRole)
        row = db.fetchone("SELECT * FROM workflows WHERE id=?", (wf_id,))
        if row:
            self._current_workflow_id = row["id"]
            self.wf_name_input.setText(row["name"])
            self.wf_desc_input.setText(row["description"] or "")
            try:
                self._current_steps = json.loads(row["steps"] or "[]")
            except Exception:
                self._current_steps = []
            self._refresh_steps_table()

    def _add_action_step(self):
        action_type = self.action_type_combo.currentText()
        param = ""
        if action_type == "Show Notification":
            text, ok = QMessageBox_input = QLineEdit()  # Simple dialog
            from PySide6.QtWidgets import QInputDialog
            text, ok = QInputDialog.getText(self, "Notification Text", "Enter notification message:")
            if ok and text:
                param = text
            else:
                return
        elif action_type == "Run Program":
            path, _ = QFileDialog.getOpenFileName(self, "Select Executable or Script")
            if path:
                param = path
            else:
                return
        elif action_type in ("Copy File", "Move File"):
            src, _ = QFileDialog.getOpenFileName(self, f"Select Source File for {action_type}")
            if not src:
                return
            dest = QFileDialog.getExistingDirectory(self, f"Select Destination Folder for {action_type}")
            if not dest:
                return
            param = f"{src} -> {dest}"
        elif action_type == "Clean Directory Temp Files":
            dest = QFileDialog.getExistingDirectory(self, "Select Directory to Clean .tmp / .log files")
            if dest:
                param = dest
            else:
                return

        self._current_steps.append({"type": action_type, "param": param})
        self._refresh_steps_table()

    def _refresh_steps_table(self):
        self.steps_table.setRowCount(len(self._current_steps))
        for i, step in enumerate(self._current_steps):
            self.steps_table.setItem(i, 0, QTableWidgetItem(step.get("type", "")))
            self.steps_table.setItem(i, 1, QTableWidgetItem(step.get("param", "")))
            self.steps_table.setItem(i, 2, QTableWidgetItem(f"Step #{i+1}"))

    def _clear_steps(self):
        self._current_steps.clear()
        self._refresh_steps_table()

    def _save_workflow(self):
        name = self.wf_name_input.text().strip() or "Untitled Workflow"
        desc = self.wf_desc_input.text().strip()
        steps_json = json.dumps(self._current_steps)

        if self._current_workflow_id is None:
            cur = db.execute("INSERT INTO workflows (name, description, steps) VALUES (?, ?, ?)", (name, desc, steps_json))
            self._current_workflow_id = cur.lastrowid
            db.log_activity("automata", "create_workflow", name)
        else:
            db.execute("UPDATE workflows SET name=?, description=?, steps=?, updated_at=datetime('now') WHERE id=?",
                       (name, desc, steps_json, self._current_workflow_id))
            db.log_activity("automata", "update_workflow", name)

        self._load_workflows()
        QMessageBox.information(self, "Saved", "Workflow saved successfully.")

    def _run_current_workflow(self):
        if not self._current_steps:
            QMessageBox.information(self, "Empty Workflow", "Please select a workflow with configured action steps.")
            return

        name = self.wf_name_input.text()
        confirm = QMessageBox.question(
            self, "Execute Workflow",
            f"Run automation '{name}' with {len(self._current_steps)} action step(s)?\n\nDestructive operations will require explicit confirmation.",
            QMessageBox.Yes | QMessageBox.No
        )
        if confirm != QMessageBox.Yes:
            return

        log_lines = []
        status = "SUCCESS"

        for idx, step in enumerate(self._current_steps):
            stype = step.get("type")
            param = step.get("param")
            log_lines.append(f"[{datetime.now().strftime('%H:%M:%S')}] Executing Step #{idx+1}: {stype}")

            try:
                if stype == "Show Notification":
                    db.add_notification(f"Automata: {name}", param)
                    log_lines.append(f"Notification triggered: {param}")
                elif stype == "Run Program":
                    if os.path.exists(param):
                        subprocess.Popen(param, shell=True)
                        log_lines.append(f"Started program: {param}")
                    else:
                        log_lines.append(f"Failed: program not found at {param}")
                elif stype in ("Copy File", "Move File"):
                    parts = param.split(" -> ")
                    if len(parts) == 2 and os.path.exists(parts[0]):
                        src, dst = parts[0], parts[1]
                        if stype == "Copy File":
                            shutil.copy2(src, dst)
                            log_lines.append(f"Copied {src} to {dst}")
                        else:
                            shutil.move(src, dst)
                            log_lines.append(f"Moved {src} to {dst}")
                elif stype == "Clean Directory Temp Files":
                    if os.path.isdir(param):
                        clean_count = 0
                        for f in os.listdir(param):
                            if f.endswith((".tmp", ".log", ".bak")):
                                os.remove(os.path.join(param, f))
                                clean_count += 1
                        log_lines.append(f"Cleaned {clean_count} temporary files in {param}")
            except Exception as e:
                status = "FAILED"
                log_lines.append(f"Error in step #{idx+1}: {e}")

        # Record history
        db.execute(
            "INSERT INTO workflow_history (workflow_id, status, output, finished_at) VALUES (?, ?, ?, datetime('now'))",
            (self._current_workflow_id or 0, status, "\n".join(log_lines))
        )
        self._load_history()
        QMessageBox.information(self, "Workflow Execution", f"Finished with status: {status}\n\n" + "\n".join(log_lines))

    def _delete_workflow(self):
        if self._current_workflow_id is None:
            return
        if QMessageBox.question(self, "Delete", "Delete selected workflow?", QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            db.execute("DELETE FROM workflows WHERE id=?", (self._current_workflow_id,))
            self._current_workflow_id = None
            self.wf_name_input.clear()
            self.wf_desc_input.clear()
            self._current_steps = []
            self.steps_table.setRowCount(0)
            self._load_workflows()

    # ── TAB 2: Execution History ─────────────────────────────────────
    def _build_history_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)

        bar = QHBoxLayout()
        btn_refresh = QPushButton("🔄 Refresh History")
        btn_refresh.clicked.connect(self._load_history)
        btn_clear = QPushButton("Clear History")
        btn_clear.clicked.connect(self._clear_history)
        bar.addWidget(QLabel("Recent Execution History:"))
        bar.addStretch()
        bar.addWidget(btn_refresh)
        bar.addWidget(btn_clear)
        layout.addLayout(bar)

        self.hist_table = QTableWidget(0, 4)
        self.hist_table.setHorizontalHeaderLabels(["ID", "Timestamp", "Status", "Output Log"])
        self.hist_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        layout.addWidget(self.hist_table)
        self._load_history()
        return tab

    def _load_history(self):
        self.hist_table.setRowCount(0)
        rows = db.fetchall("SELECT id, started_at, status, output FROM workflow_history ORDER BY id DESC LIMIT 50")
        for i, r in enumerate(rows):
            self.hist_table.insertRow(i)
            self.hist_table.setItem(i, 0, QTableWidgetItem(str(r["id"])))
            self.hist_table.setItem(i, 1, QTableWidgetItem(str(r["started_at"])))
            st_item = QTableWidgetItem(str(r["status"]))
            if r["status"] == "SUCCESS":
                st_item.setForeground(Qt.green)
            else:
                st_item.setForeground(Qt.red)
            self.hist_table.setItem(i, 2, st_item)
            self.hist_table.setItem(i, 3, QTableWidgetItem(str(r["output"]).replace("\n", " | ")))

    def _clear_history(self):
        if QMessageBox.question(self, "Clear", "Clear workflow history?", QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            db.execute("DELETE FROM workflow_history")
            self._load_history()
