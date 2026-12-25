import os
import sqlite3
from typing import Any

from database import connection_scope


def get_ss4_info() -> dict[str, Any]:
    """Return SS4 Studios identity and configured official platform links."""
    links = {
        "website": os.environ.get("SS4_WEBSITE_URL"),
        "youtube": os.environ.get("SS4_YOUTUBE_URL"),
        "instagram": os.environ.get("SS4_INSTAGRAM_URL"),
        "other": os.environ.get("SS4_OTHER_URL"),
    }
    return {
        "brand": "SS4 Studios",
        "founder": "Saksham Singla",
        "description": (
            "Explore SS4 Studios WebNovels, Manhwa, Suno AI music, software, "
            "electronics, and YouTube content."
        ),
        "official_links": {name: url for name, url in links.items() if url},
        "note": "Official links can be configured with SS4_*_URL environment variables.",
    }


def browse_catalog(category: str = "") -> list[dict[str, Any]]:
    """Browse public SS4 Studios catalog items, optionally by category."""
    category = category.strip()[:40]
    with connection_scope() as connection:
        if category:
            rows = connection.execute(
                """
                SELECT title, category, description, url
                FROM catalog_items
                WHERE category = ? COLLATE NOCASE
                ORDER BY category, title
                """,
                (category,),
            ).fetchall()
        else:
            rows = connection.execute(
                """
                SELECT title, category, description, url
                FROM catalog_items
                ORDER BY category, title
                """
            ).fetchall()
    return [_catalog_row(row) for row in rows]


def search_ss4(query: str) -> list[dict[str, Any]]:
    """Search public catalog titles, descriptions, categories, and releases."""
    query = query.strip()
    if not query or len(query) > 200:
        raise ValueError("query must contain 1 to 200 characters.")
    pattern = f"%{_escape_like(query)}%"
    with connection_scope() as connection:
        catalog_rows = connection.execute(
            """
            SELECT title, category, description, url
            FROM catalog_items
            WHERE title LIKE ? ESCAPE '\\'
               OR category LIKE ? ESCAPE '\\'
               OR description LIKE ? ESCAPE '\\'
            ORDER BY category, title
            LIMIT 50
            """,
            (pattern, pattern, pattern),
        ).fetchall()
        release_rows = connection.execute(
            """
            SELECT r.title, r.release_type AS category, r.description,
                   r.released_at, c.title AS project_title
            FROM releases r
            LEFT JOIN catalog_items c ON c.id = r.catalog_item_id
            WHERE r.title LIKE ? ESCAPE '\\'
               OR r.description LIKE ? ESCAPE '\\'
               OR r.release_type LIKE ? ESCAPE '\\'
            ORDER BY r.released_at DESC
            LIMIT 50
            """,
            (pattern, pattern, pattern),
        ).fetchall()
    return (
        [_catalog_row(row) for row in catalog_rows]
        + [
            {
                "type": "release",
                "title": row["title"],
                "category": row["category"],
                "description": row["description"],
                "project_title": row["project_title"],
                "released_at": row["released_at"],
            }
            for row in release_rows
        ]
    )


def get_latest_releases() -> list[dict[str, Any]]:
    """Return the newest public SS4 Studios chapters, tracks, and app releases."""
    with connection_scope() as connection:
        rows = connection.execute(
            """
            SELECT r.title, r.release_type, r.description, r.released_at,
                   c.title AS project_title, c.category AS project_category
            FROM releases r
            LEFT JOIN catalog_items c ON c.id = r.catalog_item_id
            ORDER BY r.released_at DESC, r.id DESC
            LIMIT 25
            """
        ).fetchall()
    return [
        {
            "title": row["title"],
            "type": row["release_type"],
            "description": row["description"],
            "released_at": row["released_at"],
            "project_title": row["project_title"],
            "project_category": row["project_category"],
        }
        for row in rows
    ]


def _catalog_row(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "title": row["title"],
        "category": row["category"],
        "description": row["description"],
        "url": row["url"],
    }


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
