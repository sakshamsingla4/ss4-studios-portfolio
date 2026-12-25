"""
SS4 NEXUS - FLOW Department
Personal productivity: tasks, projects, calendar view, progress metrics.
"""

from datetime import datetime, date

from PySide6.QtCore import Qt, QDate
from PySide6.QtGui import QFont, QColor
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QLabel,
    QPushButton, QLineEdit, QListWidget, QListWidgetItem,
    QMessageBox, QComboBox, QCheckBox, QCalendarWidget,
    QTableWidget, QTableWidgetItem, QHeaderView, QTextEdit,
    QDateEdit, QSplitter
)

from src.core.constants import *
from src.core.database import db


class FlowWidget(QWidget):
    """FLOW Department: Personal Productivity Engine."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_task_id = None
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        header = QHBoxLayout()
        title = QLabel("FLOW")
        title.setStyleSheet(f"color: {ACCENT_CYAN}; font-size: 18px; font-weight: 700; letter-spacing: 1px;")
        desc = QLabel("Offline task management, project milestones, schedule calendars & productivity stats")
        desc.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px; margin-left: 8px;")
        header.addWidget(title)
        header.addWidget(desc)
        header.addStretch()
        layout.addLayout(header)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_tasks_tab(), "Task Board")
        self.tabs.addTab(self._build_projects_tab(), "Projects")
        self.tabs.addTab(self._build_calendar_tab(), "Calendar")
        self.tabs.addTab(self._build_stats_tab(), "Productivity Stats")
        self.tabs.currentChanged.connect(self._on_tab_changed)
        layout.addWidget(self.tabs)

    # ── TAB 1: Tasks ─────────────────────────────────────────────────
    def _build_tasks_tab(self) -> QWidget:
        tab = QWidget()
        layout = QHBoxLayout(tab)

        # Left list
        left = QWidget()
        l_layout = QVBoxLayout(left)
        l_layout.setContentsMargins(0, 0, 0, 0)

        filter_bar = QHBoxLayout()
        self.filter_status = QComboBox()
        self.filter_status.addItems(["All Tasks", "Pending Only", "Completed Only"])
        self.filter_status.currentIndexChanged.connect(self._load_tasks)
        btn_new_task = QPushButton("+ New Task")
        btn_new_task.setStyleSheet(f"background-color: {ACCENT_CYAN}22; color: {ACCENT_CYAN}; border: 1px solid {ACCENT_CYAN};")
        btn_new_task.clicked.connect(self._create_new_task)

        filter_bar.addWidget(QLabel("Filter:"))
        filter_bar.addWidget(self.filter_status)
        filter_bar.addWidget(btn_new_task)
        l_layout.addLayout(filter_bar)

        self.tasks_list = QListWidget()
        self.tasks_list.itemClicked.connect(self._on_task_selected)
        l_layout.addWidget(self.tasks_list)

        btn_row = QHBoxLayout()
        btn_toggle = QPushButton("✔ Toggle Complete")
        btn_toggle.clicked.connect(self._toggle_task_complete)
        btn_del = QPushButton("Delete Task")
        btn_del.setStyleSheet(f"border-color: {DANGER}; color: {DANGER};")
        btn_del.clicked.connect(self._delete_task)
        btn_row.addWidget(btn_toggle)
        btn_row.addStretch()
        btn_row.addWidget(btn_del)
        l_layout.addLayout(btn_row)

        # Right editor
        right = QWidget()
        r_layout = QVBoxLayout(right)
        r_layout.setContentsMargins(0, 0, 0, 0)

        row1 = QHBoxLayout()
        self.task_title_input = QLineEdit()
        self.task_title_input.setPlaceholderText("Task title...")
        self.task_priority_combo = QComboBox()
        self.task_priority_combo.addItems(["Low", "Medium", "High", "Critical"])
        self.task_due_edit = QDateEdit()
        self.task_due_edit.setCalendarPopup(True)
        self.task_due_edit.setDate(QDate.currentDate())

        row1.addWidget(QLabel("Title:"))
        row1.addWidget(self.task_title_input, 1)
        row1.addWidget(QLabel("Priority:"))
        row1.addWidget(self.task_priority_combo)
        row1.addWidget(QLabel("Due:"))
        row1.addWidget(self.task_due_edit)
        r_layout.addLayout(row1)

        row2 = QHBoxLayout()
        self.task_project_combo = QComboBox()
        btn_save_task = QPushButton("Save Task")
        btn_save_task.setStyleSheet(f"background-color: {ACCENT_CYAN}22; color: {ACCENT_CYAN}; border: 1px solid {ACCENT_CYAN};")
        btn_save_task.clicked.connect(self._save_task)

        row2.addWidget(QLabel("Project:"))
        row2.addWidget(self.task_project_combo, 1)
        row2.addWidget(btn_save_task)
        r_layout.addLayout(row2)

        self.task_desc_input = QTextEdit()
        self.task_desc_input.setPlaceholderText("Task details & notes...")
        r_layout.addWidget(self.task_desc_input)

        split = QSplitter(Qt.Horizontal)
        split.addWidget(left)
        split.addWidget(right)
        split.setStretchFactor(0, 1)
        split.setStretchFactor(1, 2)
        layout.addWidget(split)

        self._refresh_project_dropdown()
        self._load_tasks()
        return tab

    def _refresh_project_dropdown(self):
        self.task_project_combo.clear()
        self.task_project_combo.addItem("None", None)
        projs = db.fetchall("SELECT id, name FROM projects ORDER BY name ASC")
        for p in projs:
            self.task_project_combo.addItem(p["name"], p["id"])

    def _load_tasks(self):
        self.tasks_list.clear()
        f = self.filter_status.currentText()
        sql = "SELECT id, title, priority, due_date, completed FROM tasks"
        if f == "Pending Only":
            sql += " WHERE completed=0"
        elif f == "Completed Only":
            sql += " WHERE completed=1"
        sql += " ORDER BY completed ASC, id DESC"

        rows = db.fetchall(sql)
        for r in rows:
            check = "✔ " if r["completed"] else "○ "
            item = QListWidgetItem(f"{check}[{r['priority'].upper()}] {r['title']} (Due: {r['due_date']})")
            item.setData(Qt.UserRole, r["id"])
            if r["completed"]:
                item.setForeground(QColor(TEXT_DIM))
            self.tasks_list.addItem(item)

    def _create_new_task(self):
        self._current_task_id = None
        self.task_title_input.setText("New Task")
        self.task_desc_input.clear()
        self.task_priority_combo.setCurrentText("Medium")
        self.task_due_edit.setDate(QDate.currentDate())
        self.task_title_input.setFocus()

    def _on_task_selected(self, item: QListWidgetItem):
        tid = item.data(Qt.UserRole)
        row = db.fetchone("SELECT * FROM tasks WHERE id=?", (tid,))
        if row:
            self._current_task_id = row["id"]
            self.task_title_input.setText(row["title"])
            self.task_desc_input.setText(row["description"] or "")
            self.task_priority_combo.setCurrentText(row["priority"].capitalize())
            if row["due_date"]:
                d = QDate.fromString(row["due_date"], "yyyy-MM-dd")
                if d.isValid():
                    self.task_due_edit.setDate(d)

    def _save_task(self):
        title = self.task_title_input.text().strip() or "Untitled Task"
        desc = self.task_desc_input.toPlainText()
        prio = self.task_priority_combo.currentText().lower()
        due = self.task_due_edit.date().toString("yyyy-MM-dd")
        proj_id = self.task_project_combo.currentData()

        if self._current_task_id is None:
            cur = db.execute(
                "INSERT INTO tasks (title, description, priority, due_date, project_id) VALUES (?, ?, ?, ?, ?)",
                (title, desc, prio, due, proj_id)
            )
            self._current_task_id = cur.lastrowid
            db.log_activity("flow", "create_task", title)
        else:
            db.execute(
                "UPDATE tasks SET title=?, description=?, priority=?, due_date=?, project_id=?, updated_at=datetime('now') WHERE id=?",
                (title, desc, prio, due, proj_id, self._current_task_id)
            )
            db.log_activity("flow", "update_task", title)

        self._load_tasks()
        QMessageBox.information(self, "Task Saved", "Task saved successfully.")

    def _toggle_task_complete(self):
        if self._current_task_id is None:
            return
        row = db.fetchone("SELECT completed FROM tasks WHERE id=?", (self._current_task_id,))
        if row:
            new_val = 0 if row["completed"] else 1
            db.execute("UPDATE tasks SET completed=? WHERE id=?", (new_val, self._current_task_id))
            self._load_tasks()

    def _delete_task(self):
        if self._current_task_id is None:
            return
        if QMessageBox.question(self, "Delete Task", "Delete selected task?", QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            db.execute("DELETE FROM tasks WHERE id=?", (self._current_task_id,))
            self._current_task_id = None
            self.task_title_input.clear()
            self.task_desc_input.clear()
            self._load_tasks()

    # ── TAB 2: Projects ──────────────────────────────────────────────
    def _build_projects_tab(self) -> QWidget:
        tab = QWidget()
        l = QVBoxLayout(tab)

        top = QHBoxLayout()
        self.proj_name_input = QLineEdit()
        self.proj_name_input.setPlaceholderText("New Project Name...")
        self.proj_desc_input = QLineEdit()
        self.proj_desc_input.setPlaceholderText("Description...")
        btn_add = QPushButton("+ Add Project")
        btn_add.setStyleSheet(f"background-color: {ACCENT_CYAN}22; color: {ACCENT_CYAN}; border: 1px solid {ACCENT_CYAN};")
        btn_add.clicked.connect(self._add_project)

        top.addWidget(self.proj_name_input)
        top.addWidget(self.proj_desc_input, 1)
        top.addWidget(btn_add)
        l.addLayout(top)

        self.proj_table = QTableWidget(0, 3)
        self.proj_table.setHorizontalHeaderLabels(["Project ID", "Name", "Description"])
        self.proj_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        l.addWidget(self.proj_table)

        btn_del = QPushButton("Delete Project")
        btn_del.setStyleSheet(f"border-color: {DANGER}; color: {DANGER};")
        btn_del.clicked.connect(self._delete_project)
        l.addWidget(btn_del)

        self._load_projects()
        return tab

    def _load_projects(self):
        self.proj_table.setRowCount(0)
        rows = db.fetchall("SELECT id, name, description FROM projects ORDER BY id DESC")
        for i, r in enumerate(rows):
            self.proj_table.insertRow(i)
            self.proj_table.setItem(i, 0, QTableWidgetItem(str(r["id"])))
            self.proj_table.setItem(i, 1, QTableWidgetItem(r["name"]))
            self.proj_table.setItem(i, 2, QTableWidgetItem(r["description"] or ""))
        self._refresh_project_dropdown()

    def _add_project(self):
        n = self.proj_name_input.text().strip()
        d = self.proj_desc_input.text().strip()
        if not n:
            return
        db.execute("INSERT INTO projects (name, description) VALUES (?, ?)", (n, d))
        self.proj_name_input.clear()
        self.proj_desc_input.clear()
        self._load_projects()

    def _delete_project(self):
        curr = self.proj_table.currentRow()
        if curr < 0:
            return
        pid = self.proj_table.item(curr, 0).text()
        if QMessageBox.question(self, "Delete", "Delete this project?", QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            db.execute("DELETE FROM projects WHERE id=?", (pid,))
            self._load_projects()

    # ── TAB 3: Calendar ──────────────────────────────────────────────
    def _build_calendar_tab(self) -> QWidget:
        tab = QWidget()
        l = QVBoxLayout(tab)

        self.calendar = QCalendarWidget()
        self.calendar.clicked.connect(self._on_calendar_date_clicked)
        l.addWidget(self.calendar)

        self.cal_tasks_list = QListWidget()
        l.addWidget(QLabel("Tasks due on selected date:"))
        l.addWidget(self.cal_tasks_list)
        return tab

    def _on_calendar_date_clicked(self, date: QDate):
        self.cal_tasks_list.clear()
        d_str = date.toString("yyyy-MM-dd")
        rows = db.fetchall("SELECT title, priority, completed FROM tasks WHERE due_date=?", (d_str,))
        for r in rows:
            st = "✔ Completed" if r["completed"] else "○ Pending"
            self.cal_tasks_list.addItem(f"[{st}] [{r['priority'].upper()}] {r['title']}")
        if not rows:
            self.cal_tasks_list.addItem(f"No tasks scheduled for {d_str}.")

    # ── TAB 4: Stats ─────────────────────────────────────────────────
    def _build_stats_tab(self) -> QWidget:
        tab = QWidget()
        self.stats_layout = QVBoxLayout(tab)
        self.stats_label = QLabel()
        self.stats_label.setStyleSheet(f"font-size: 14px; color: {TEXT_PRIMARY}; line-height: 24px;")
        self.stats_layout.addWidget(self.stats_label)
        self.stats_layout.addStretch()
        return tab

    def _refresh_stats(self):
        total = db.fetchone("SELECT COUNT(*) as c FROM tasks")["c"]
        completed = db.fetchone("SELECT COUNT(*) as c FROM tasks WHERE completed=1")["c"]
        pending = total - completed
        rate = (completed / max(total, 1)) * 100

        high_prio = db.fetchone("SELECT COUNT(*) as c FROM tasks WHERE priority='high' AND completed=0")["c"]
        projs = db.fetchone("SELECT COUNT(*) as c FROM projects")["c"]

        self.stats_label.setText(f"""
=======================================================
SS4 NEXUS — FLOW PRODUCTIVITY SCORECARD
=======================================================
Total Tasks Registered:        {total}
Tasks Completed:               {completed}
Tasks Pending:                 {pending}
Overall Completion Rate:       {rate:.1f}%

URGENCY METRICS:
High / Critical Pending:       {high_prio}
Active Projects:               {projs}

Status: {"🔥 Highly Productive!" if rate >= 70 else "⚡ On Track" if rate >= 40 else "📋 Tasks Awaiting Attention"}
=======================================================
""")

    def _on_tab_changed(self, idx: int):
        if idx == 3:
            self._refresh_stats()
