import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


DATABASE_PATH = Path(os.environ.get("SS4_DATABASE_PATH", "ss4_public.db"))

SEED_ITEMS = (
    (
        "The Gods Requested the Boy",
        "webnovel",
        "An SS4 Studios WebNovel.",
    ),
    (
        "The First Mage",
        "manhwa",
        "An SS4 Studios Manhwa.",
    ),
    (
        "SS4 Studios Suno AI Music",
        "music",
        "Suno AI music from SS4 Studios.",
    ),
    (
        "SS4 Studios Software",
        "software",
        "Software projects from SS4 Studios.",
    ),
    (
        "SS4 Studios Electronics",
        "electronics",
        "Electronics projects from SS4 Studios.",
    ),
    (
        "SS4 Studios on YouTube",
        "youtube",
        "SS4 Studios videos and channel updates.",
    ),
)


def get_connection() -> sqlite3.Connection:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 10000")
    return connection


@contextmanager
def connection_scope() -> Iterator[sqlite3.Connection]:
    connection = get_connection()
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database() -> None:
    with connection_scope() as connection:
        connection.execute("PRAGMA journal_mode = WAL")
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS catalog_items (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL UNIQUE COLLATE NOCASE,
                category TEXT NOT NULL,
                description TEXT NOT NULL,
                url TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS releases (
                id INTEGER PRIMARY KEY,
                catalog_item_id INTEGER REFERENCES catalog_items(id),
                title TEXT NOT NULL,
                release_type TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                released_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE INDEX IF NOT EXISTS releases_latest_idx
                ON releases(released_at DESC);
            CREATE INDEX IF NOT EXISTS catalog_category_idx
                ON catalog_items(category);

            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                handle TEXT NOT NULL UNIQUE COLLATE NOCASE,
                auth_subject TEXT UNIQUE,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS user_bookmarks (
                id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id),
                catalog_item_id INTEGER NOT NULL REFERENCES catalog_items(id),
                note TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, catalog_item_id)
            );

            CREATE TABLE IF NOT EXISTS user_feedback (
                id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id),
                project_title TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS write_events (
                id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id),
                action TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE INDEX IF NOT EXISTS write_events_user_action_idx
                ON write_events(user_id, action, created_at);
            """
        )
        connection.executemany(
            """
            INSERT OR IGNORE INTO catalog_items (title, category, description)
            VALUES (?, ?, ?)
            """,
            SEED_ITEMS,
        )


def ensure_user(connection: sqlite3.Connection, handle: str) -> int:
    connection.execute(
        "INSERT OR IGNORE INTO users (handle) VALUES (?)",
        (handle,),
    )
    row = connection.execute(
        "SELECT id FROM users WHERE handle = ? COLLATE NOCASE",
        (handle,),
    ).fetchone()
    if row is None:
        raise RuntimeError("Unable to create or find the user record.")
    return int(row["id"])


def check_write_limit(
    connection: sqlite3.Connection,
    user_id: int,
    action: str,
    hourly_limit: int,
    global_hourly_limit: int,
) -> None:
    connection.execute(
        "DELETE FROM write_events WHERE created_at < datetime('now', '-1 day')"
    )
    count = connection.execute(
        """
        SELECT COUNT(*) AS count
        FROM write_events
        WHERE user_id = ? AND action = ?
          AND created_at >= datetime('now', '-1 hour')
        """,
        (user_id, action),
    ).fetchone()["count"]
    if count >= hourly_limit:
        raise ValueError(
            f"Rate limit reached: at most {hourly_limit} {action} writes per hour."
        )
    global_count = connection.execute(
        """
        SELECT COUNT(*) AS count
        FROM write_events
        WHERE action = ? AND created_at >= datetime('now', '-1 hour')
        """,
        (action,),
    ).fetchone()["count"]
    if global_count >= global_hourly_limit:
        raise ValueError(
            f"Service rate limit reached: at most {global_hourly_limit} {action} writes per hour."
        )
    connection.execute(
        "INSERT INTO write_events (user_id, action) VALUES (?, ?)",
        (user_id, action),
    )
