import re
import sqlite3

from database import check_write_limit, connection_scope, ensure_user


_HANDLE_PATTERN = re.compile(r"^[A-Za-z0-9_.-]{1,40}$")


def bookmark_project(
    title: str,
    user_handle: str = "guest",
    note: str = "",
) -> dict[str, str]:
    """Save a catalog bookmark or reading progress note for a user handle."""
    title = _validate_text(title, "title", 200)
    user_handle = _validate_handle(user_handle)
    note = _validate_text(note, "note", 1000, allow_empty=True)
    with connection_scope() as connection:
        user_id = ensure_user(connection, user_handle)
        item = connection.execute(
            "SELECT id, title FROM catalog_items WHERE title = ? COLLATE NOCASE",
            (title,),
        ).fetchone()
        if item is None:
            raise ValueError("Project not found in the public SS4 Studios catalog.")
        exists = connection.execute(
            """
            SELECT 1 FROM user_bookmarks
            WHERE user_id = ? AND catalog_item_id = ?
            """,
            (user_id, item["id"]),
        ).fetchone()
        check_write_limit(
            connection,
            user_id,
            "bookmark" if exists is None else "bookmark update",
            30,
            500,
        )
        connection.execute(
            """
            INSERT INTO user_bookmarks (user_id, catalog_item_id, note)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id, catalog_item_id)
            DO UPDATE SET note = excluded.note, updated_at = CURRENT_TIMESTAMP
            """,
            (user_id, item["id"], note),
        )
    return {
        "status": "saved",
        "title": item["title"],
        "user_handle": user_handle,
        "note": note,
    }


def get_my_bookmarks(user_handle: str = "guest") -> list[dict[str, str]]:
    """List bookmarks associated with a user handle."""
    user_handle = _validate_handle(user_handle)
    with connection_scope() as connection:
        rows = connection.execute(
            """
            SELECT c.title, c.category, b.note, b.updated_at
            FROM user_bookmarks b
            JOIN users u ON u.id = b.user_id
            JOIN catalog_items c ON c.id = b.catalog_item_id
            WHERE u.handle = ? COLLATE NOCASE
            ORDER BY b.updated_at DESC, c.title
            """,
            (user_handle,),
        ).fetchall()
    return [
        {
            "title": row["title"],
            "category": row["category"],
            "note": row["note"],
            "updated_at": row["updated_at"],
        }
        for row in rows
    ]


def submit_fan_feedback(
    user_handle: str,
    project_title: str,
    message: str,
) -> dict[str, str]:
    """Send an idea, review, or bug report for SS4 Studios."""
    user_handle = _validate_handle(user_handle)
    project_title = _validate_text(project_title, "project_title", 200)
    message = _validate_text(message, "message", 2000)
    with connection_scope() as connection:
        user_id = ensure_user(connection, user_handle)
        check_write_limit(connection, user_id, "feedback", 5, 100)
        connection.execute(
            """
            INSERT INTO user_feedback (user_id, project_title, message)
            VALUES (?, ?, ?)
            """,
            (user_id, project_title, message),
        )
    return {
        "status": "received",
        "project_title": project_title,
        "message": "Thank you. Your feedback was saved for SS4 Studios.",
    }


def _validate_handle(value: str) -> str:
    handle = value.strip()
    if not _HANDLE_PATTERN.fullmatch(handle):
        raise ValueError(
            "user_handle must be 1-40 characters using letters, numbers, '.', '_' or '-'."
        )
    return handle


def _validate_text(
    value: str,
    name: str,
    max_length: int,
    allow_empty: bool = False,
) -> str:
    text = value.strip()
    minimum = 0 if allow_empty else 1
    if not minimum <= len(text) <= max_length:
        raise ValueError(f"{name} must contain {minimum} to {max_length} characters.")
    return text
