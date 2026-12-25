"""
SS4 NEXUS - Database Manager
Central SQLite database service with migration support.
"""

import sqlite3
import os
import shutil
import logging
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Singleton database manager for SS4 NEXUS."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if hasattr(self, "_initialized"):
            return
        self._initialized = True
        self._conn = None
        self._db_path = None

    def initialize(self, db_path: str):
        """Initialize and connect to the database."""
        self._db_path = db_path
        dirname = os.path.dirname(db_path)
        if dirname:
            os.makedirs(dirname, exist_ok=True)
        self._connect()
        self._run_migrations()
        logger.info(f"Database initialized at {db_path}")

    def _connect(self):
        self._conn = sqlite3.connect(self._db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA foreign_keys=ON")

    def _run_migrations(self):
        """Create all tables if they don't exist."""
        c = self._conn.cursor()

        # app_settings
        c.execute("""CREATE TABLE IF NOT EXISTS app_settings (
            key TEXT PRIMARY KEY,
            value TEXT,
            updated_at TEXT DEFAULT (datetime('now'))
        )""")

        # user_preferences
        c.execute("""CREATE TABLE IF NOT EXISTS user_preferences (
            key TEXT PRIMARY KEY,
            value TEXT,
            updated_at TEXT DEFAULT (datetime('now'))
        )""")

        # notes
        c.execute("""CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT,
            category TEXT DEFAULT 'General',
            tags TEXT DEFAULT '',
            is_favorite INTEGER DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now'))
        )""")

        # tasks
        c.execute("""CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            project_id INTEGER,
            priority TEXT DEFAULT 'medium',
            due_date TEXT,
            completed INTEGER DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now'))
        )""")

        # projects
        c.execute("""CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            color TEXT DEFAULT '#00d4ff',
            created_at TEXT DEFAULT (datetime('now'))
        )""")

        # bookmarks
        c.execute("""CREATE TABLE IF NOT EXISTS bookmarks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            url TEXT NOT NULL,
            category TEXT DEFAULT 'General',
            tags TEXT DEFAULT '',
            is_favorite INTEGER DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now'))
        )""")

        # snippets
        c.execute("""CREATE TABLE IF NOT EXISTS snippets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            language TEXT DEFAULT 'text',
            tags TEXT DEFAULT '',
            is_favorite INTEGER DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now'))
        )""")

        # clipboard_history
        c.execute("""CREATE TABLE IF NOT EXISTS clipboard_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content TEXT NOT NULL,
            content_type TEXT DEFAULT 'text',
            is_pinned INTEGER DEFAULT 0,
            pinned INTEGER DEFAULT 0,
            category TEXT DEFAULT 'General',
            created_at TEXT DEFAULT (datetime('now'))
        )""")
        try:
            c.execute("ALTER TABLE clipboard_history ADD COLUMN pinned INTEGER DEFAULT 0")
        except sqlite3.OperationalError:
            pass

        # favorites
        c.execute("""CREATE TABLE IF NOT EXISTS favorites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            department_id TEXT NOT NULL,
            tool_id TEXT NOT NULL,
            tool_name TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now'))
        )""")

        # workflows
        c.execute("""CREATE TABLE IF NOT EXISTS workflows (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            steps TEXT DEFAULT '[]',
            is_enabled INTEGER DEFAULT 1,
            schedule TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now'))
        )""")

        # workflow_history
        c.execute("""CREATE TABLE IF NOT EXISTS workflow_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            workflow_id INTEGER,
            status TEXT,
            output TEXT,
            started_at TEXT DEFAULT (datetime('now')),
            finished_at TEXT
        )""")

        # notifications
        c.execute("""CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            message TEXT,
            level TEXT DEFAULT 'info',
            is_read INTEGER DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now'))
        )""")

        # activity_history
        c.execute("""CREATE TABLE IF NOT EXISTS activity_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            department_id TEXT,
            action TEXT,
            detail TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        )""")

        # vault_metadata (passwords stored separately via encrypted file)
        c.execute("""CREATE TABLE IF NOT EXISTS vault_metadata (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT DEFAULT 'General',
            label TEXT NOT NULL,
            username TEXT,
            url TEXT,
            notes TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now'))
        )""")

        # games
        c.execute("""CREATE TABLE IF NOT EXISTS games (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            path TEXT,
            category TEXT DEFAULT 'General',
            notes TEXT,
            last_played TEXT,
            play_count INTEGER DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now'))
        )""")

        self._conn.commit()
        logger.info("Database migrations complete.")

    # --- Generic helpers ---

    def execute(self, sql: str, params=()):
        try:
            cur = self._conn.execute(sql, params)
            self._conn.commit()
            return cur
        except sqlite3.Error as e:
            logger.error(f"DB execute error: {e} | SQL: {sql}")
            raise

    def fetchall(self, sql: str, params=()):
        try:
            return self._conn.execute(sql, params).fetchall()
        except sqlite3.Error as e:
            logger.error(f"DB fetchall error: {e}")
            return []

    def fetchone(self, sql: str, params=()):
        try:
            return self._conn.execute(sql, params).fetchone()
        except sqlite3.Error as e:
            logger.error(f"DB fetchone error: {e}")
            return None

    # --- Settings ---

    def get_setting(self, key: str, default=None):
        row = self.fetchone("SELECT value FROM app_settings WHERE key=?", (key,))
        return row["value"] if row else default

    def set_setting(self, key: str, value: str):
        self.execute(
            "INSERT OR REPLACE INTO app_settings(key,value,updated_at) VALUES(?,?,datetime('now'))",
            (key, str(value))
        )

    def get_pref(self, key: str, default=None):
        row = self.fetchone("SELECT value FROM user_preferences WHERE key=?", (key,))
        return row["value"] if row else default

    def set_pref(self, key: str, value: str):
        self.execute(
            "INSERT OR REPLACE INTO user_preferences(key,value,updated_at) VALUES(?,?,datetime('now'))",
            (key, str(value))
        )

    # --- Activity ---

    def log_activity(self, department_id: str, action: str, detail: str = ""):
        self.execute(
            "INSERT INTO activity_history(department_id,action,detail) VALUES(?,?,?)",
            (department_id, action, detail)
        )

    def get_recent_activity(self, limit: int = 20):
        return self.fetchall(
            "SELECT * FROM activity_history ORDER BY created_at DESC LIMIT ?",
            (limit,)
        )

    # --- Notifications ---

    def add_notification(self, title: str, message: str, level: str = "info"):
        self.execute(
            "INSERT INTO notifications(title,message,level) VALUES(?,?,?)",
            (title, message, level)
        )

    def get_notifications(self, unread_only: bool = False):
        if unread_only:
            return self.fetchall("SELECT * FROM notifications WHERE is_read=0 ORDER BY created_at DESC")
        return self.fetchall("SELECT * FROM notifications ORDER BY created_at DESC LIMIT 100")

    def mark_all_read(self):
        self.execute("UPDATE notifications SET is_read=1")

    def backup(self, backup_dir: str):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        dest = os.path.join(backup_dir, f"nexus_backup_{ts}.db")
        shutil.copy2(self._db_path, dest)
        logger.info(f"Database backed up to {dest}")
        return dest

    def commit(self):
        if self._conn:
            self._conn.commit()

    def close(self):
        if self._conn:
            self._conn.close()


# Global singleton
db = DatabaseManager()
