# =============================================================================
# SS4 Studios — Aether-Forge Meta-Engine
# aether_forge/utils/storage.py — JSON / SQLite persistence helpers
# =============================================================================
# Two complementary storage strategies:
#
#   SQLiteStore — relational persistence for structured records (agents, tasks,
#                 fitness results, evolution logs).  Uses aiosqlite for async I/O.
#
#   JSONStore   — lightweight key-value snapshots dumped as pretty-printed JSON
#                 files.  Used for session exports, lore caching, and quick reads.
# =============================================================================

from __future__ import annotations

import asyncio
import json
import logging
import pathlib
import sqlite3
import time
from typing import Any

import aiosqlite  # type: ignore   # pip install aiosqlite

from aether_forge.config import DB_PATH, JSON_DIR
from aether_forge.utils.logger import get_logger

log: logging.Logger = get_logger(__name__)


# ===========================================================================
# SQLiteStore
# ===========================================================================

# DDL executed on first connection — creates all required tables if absent.
_SCHEMA_SQL = """
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS agents (
    id              TEXT    PRIMARY KEY,
    name            TEXT    NOT NULL,
    system_prompt   TEXT    NOT NULL,
    task_id         TEXT,
    status          TEXT    NOT NULL DEFAULT 'idle',
    output          TEXT,
    fitness_score   REAL    DEFAULT 0.0,
    iteration_count INTEGER DEFAULT 0,
    created_at      REAL    NOT NULL,
    last_run_at     REAL
);

CREATE TABLE IF NOT EXISTS tasks (
    id          TEXT    PRIMARY KEY,
    goal_id     TEXT    NOT NULL,
    description TEXT    NOT NULL,
    index_in_goal INTEGER NOT NULL DEFAULT 0,
    status      TEXT    NOT NULL DEFAULT 'pending',
    created_at  REAL    NOT NULL
);

CREATE TABLE IF NOT EXISTS fitness_results (
    id              TEXT    PRIMARY KEY,
    agent_id        TEXT    NOT NULL REFERENCES agents(id),
    task_id         TEXT    NOT NULL,
    score           REAL    NOT NULL,
    passed          INTEGER NOT NULL,   -- 0 or 1
    syntax_ok       INTEGER,
    logic_ok        INTEGER,
    format_ok       INTEGER,
    failure_reason  TEXT,
    evaluated_at    REAL    NOT NULL
);

CREATE TABLE IF NOT EXISTS evolution_logs (
    id              TEXT    PRIMARY KEY,
    agent_id        TEXT    NOT NULL REFERENCES agents(id),
    task_id         TEXT    NOT NULL,
    iteration       INTEGER NOT NULL,
    original_prompt TEXT    NOT NULL,
    mutated_prompt  TEXT    NOT NULL,
    fitness_before  REAL,
    fitness_after   REAL,
    created_at      REAL    NOT NULL
);

CREATE TABLE IF NOT EXISTS lore_entries (
    id          TEXT    PRIMARY KEY,
    source      TEXT    NOT NULL,
    content     TEXT    NOT NULL,
    embedding   BLOB,               -- optional serialised vector for similarity search
    tags        TEXT,               -- JSON array of string tags
    created_at  REAL    NOT NULL
);

CREATE TABLE IF NOT EXISTS telemetry_events (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type  TEXT    NOT NULL,
    payload     TEXT    NOT NULL,   -- JSON
    recorded_at REAL    NOT NULL
);
"""


class SQLiteStore:
    """
    Async SQLite persistence layer backed by aiosqlite.

    All public methods are coroutines.  Obtain the singleton instance with
    ``await SQLiteStore.get()``.
    """

    _instance: "SQLiteStore | None" = None
    _db: aiosqlite.Connection | None = None
    _lock: asyncio.Lock | None = None

    @classmethod
    async def get(cls) -> "SQLiteStore":
        """Return (or create) the singleton, initialising the schema."""
        if cls._instance is None:
            inst = cls()
            inst._lock = asyncio.Lock()
            inst._db   = await aiosqlite.connect(str(DB_PATH))
            inst._db.row_factory = aiosqlite.Row
            await inst._db.executescript(_SCHEMA_SQL)
            await inst._db.commit()
            log.info("SQLiteStore initialised at %s", DB_PATH)
            cls._instance = inst
        return cls._instance

    # ------------------------------------------------------------------
    # Generic CRUD helpers
    # ------------------------------------------------------------------

    async def execute(self, sql: str, params: tuple = ()) -> None:
        """Execute a write statement (INSERT / UPDATE / DELETE)."""
        async with self._lock:  # type: ignore[union-attr]
            await self._db.execute(sql, params)   # type: ignore[union-attr]
            await self._db.commit()               # type: ignore[union-attr]

    async def fetchone(self, sql: str, params: tuple = ()) -> dict[str, Any] | None:
        """Execute a SELECT and return the first row as a dict, or None."""
        async with self._lock:  # type: ignore[union-attr]
            cursor = await self._db.execute(sql, params)   # type: ignore[union-attr]
            row    = await cursor.fetchone()
            return dict(row) if row else None

    async def fetchall(self, sql: str, params: tuple = ()) -> list[dict[str, Any]]:
        """Execute a SELECT and return all rows as a list of dicts."""
        async with self._lock:  # type: ignore[union-attr]
            cursor = await self._db.execute(sql, params)   # type: ignore[union-attr]
            rows   = await cursor.fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Agent helpers
    # ------------------------------------------------------------------

    async def upsert_agent(self, agent_data: dict[str, Any]) -> None:
        """Insert or replace an agent record."""
        await self.execute(
            """
            INSERT INTO agents
                (id, name, system_prompt, task_id, status, output,
                 fitness_score, iteration_count, created_at, last_run_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                status          = excluded.status,
                output          = excluded.output,
                fitness_score   = excluded.fitness_score,
                iteration_count = excluded.iteration_count,
                last_run_at     = excluded.last_run_at
            """,
            (
                agent_data["id"],
                agent_data["name"],
                agent_data["system_prompt"],
                agent_data.get("task_id"),
                agent_data.get("status", "idle"),
                agent_data.get("output"),
                agent_data.get("fitness_score", 0.0),
                agent_data.get("iteration_count", 0),
                agent_data.get("created_at", time.time()),
                agent_data.get("last_run_at"),
            ),
        )

    async def get_agent(self, agent_id: str) -> dict[str, Any] | None:
        """Fetch a single agent by ID."""
        return await self.fetchone("SELECT * FROM agents WHERE id = ?", (agent_id,))

    async def list_agents(self) -> list[dict[str, Any]]:
        """Return all agent records."""
        return await self.fetchall("SELECT * FROM agents ORDER BY created_at DESC")

    # ------------------------------------------------------------------
    # Task helpers
    # ------------------------------------------------------------------

    async def upsert_task(self, task_data: dict[str, Any]) -> None:
        """Insert or replace a task record."""
        await self.execute(
            """
            INSERT INTO tasks (id, goal_id, description, index_in_goal, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET status = excluded.status
            """,
            (
                task_data["id"],
                task_data["goal_id"],
                task_data["description"],
                task_data.get("index_in_goal", 0),
                task_data.get("status", "pending"),
                task_data.get("created_at", time.time()),
            ),
        )

    # ------------------------------------------------------------------
    # Fitness result helpers
    # ------------------------------------------------------------------

    async def save_fitness_result(self, result: dict[str, Any]) -> None:
        """Persist a fitness evaluation result."""
        await self.execute(
            """
            INSERT OR REPLACE INTO fitness_results
                (id, agent_id, task_id, score, passed,
                 syntax_ok, logic_ok, format_ok, failure_reason, evaluated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                result["id"],
                result["agent_id"],
                result["task_id"],
                result["score"],
                int(result["passed"]),
                int(result.get("syntax_ok", False)),
                int(result.get("logic_ok", False)),
                int(result.get("format_ok", False)),
                result.get("failure_reason"),
                result.get("evaluated_at", time.time()),
            ),
        )

    # ------------------------------------------------------------------
    # Evolution log helpers
    # ------------------------------------------------------------------

    async def save_evolution_log(self, entry: dict[str, Any]) -> None:
        """Persist one step of an evolution log."""
        await self.execute(
            """
            INSERT OR REPLACE INTO evolution_logs
                (id, agent_id, task_id, iteration,
                 original_prompt, mutated_prompt,
                 fitness_before, fitness_after, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                entry["id"],
                entry["agent_id"],
                entry["task_id"],
                entry["iteration"],
                entry["original_prompt"],
                entry["mutated_prompt"],
                entry.get("fitness_before"),
                entry.get("fitness_after"),
                entry.get("created_at", time.time()),
            ),
        )

    # ------------------------------------------------------------------
    # Lore helpers
    # ------------------------------------------------------------------

    async def save_lore_entry(self, entry: dict[str, Any]) -> None:
        """Persist a lore entry."""
        await self.execute(
            """
            INSERT OR REPLACE INTO lore_entries
                (id, source, content, embedding, tags, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                entry["id"],
                entry["source"],
                entry["content"],
                entry.get("embedding"),
                json.dumps(entry.get("tags", [])),
                entry.get("created_at", time.time()),
            ),
        )

    async def search_lore(self, keyword: str, limit: int = 20) -> list[dict[str, Any]]:
        """
        Full-text keyword search over lore content.
        Returns up to *limit* results ordered by recency.
        """
        return await self.fetchall(
            "SELECT * FROM lore_entries WHERE content LIKE ? ORDER BY created_at DESC LIMIT ?",
            (f"%{keyword}%", limit),
        )

    async def all_lore(self, limit: int = 100) -> list[dict[str, Any]]:
        """Return the most recent *limit* lore entries."""
        return await self.fetchall(
            "SELECT * FROM lore_entries ORDER BY created_at DESC LIMIT ?",
            (limit,),
        )

    # ------------------------------------------------------------------
    # Telemetry helpers
    # ------------------------------------------------------------------

    async def record_telemetry_event(self, event_type: str, payload: dict[str, Any]) -> None:
        """Append a telemetry event record."""
        await self.execute(
            "INSERT INTO telemetry_events (event_type, payload, recorded_at) VALUES (?, ?, ?)",
            (event_type, json.dumps(payload), time.time()),
        )

    async def close(self) -> None:
        """Close the database connection cleanly."""
        if self._db:
            await self._db.close()
            log.info("SQLiteStore connection closed.")


# ===========================================================================
# JSONStore
# ===========================================================================

class JSONStore:
    """
    Lightweight async JSON file store.

    Keys map to files under JSON_DIR.  Values must be JSON-serialisable.
    Writes are atomic: data is first written to a temp file then renamed.
    """

    @staticmethod
    def _path(key: str) -> pathlib.Path:
        # Sanitise key to a safe filename component
        safe = "".join(c if c.isalnum() or c in "-_." else "_" for c in key)
        return JSON_DIR / f"{safe}.json"

    @classmethod
    async def save(cls, key: str, data: Any) -> None:
        """
        Persist *data* as pretty-printed JSON under *key*.
        Atomic: writes to a temp file first, then renames.
        """
        path = cls._path(key)
        tmp  = path.with_suffix(".tmp")

        loop = asyncio.get_event_loop()
        text = json.dumps(data, indent=2, ensure_ascii=False, default=str)

        await loop.run_in_executor(None, tmp.write_text, text, "utf-8")
        await loop.run_in_executor(None, tmp.replace, path)
        log.debug("JSONStore.save: %s (%d bytes)", path.name, len(text))

    @classmethod
    async def load(cls, key: str) -> Any | None:
        """
        Load and parse JSON from *key*.  Returns None if the file does not exist.
        """
        path = cls._path(key)
        if not path.exists():
            return None
        loop = asyncio.get_event_loop()
        text = await loop.run_in_executor(None, path.read_text, "utf-8")
        return json.loads(text)

    @classmethod
    async def delete(cls, key: str) -> None:
        """Remove the JSON file for *key* if it exists."""
        path = cls._path(key)
        if path.exists():
            path.unlink()
            log.debug("JSONStore.delete: %s", path.name)

    @classmethod
    def list_keys(cls) -> list[str]:
        """Return all available keys (file stems) in the JSON store."""
        return [p.stem for p in JSON_DIR.glob("*.json")]


# ===========================================================================
# LoreStorage — Filesystem / Project-based Lore Storage
# ===========================================================================

class LoreStorage:
    """
    Synchronous / asynchronous storage helper for lore projects.
    Stores project documents as text / markdown files under DATA_DIR / 'lore_projects'.
    """

    _instance: "LoreStorage | None" = None

    def __init__(self) -> None:
        from aether_forge.config import DATA_DIR
        self._dir = DATA_DIR / "lore_projects"
        self._dir.mkdir(parents=True, exist_ok=True)

    @classmethod
    def get_instance(cls) -> "LoreStorage":
        """Singleton accessor."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def list_projects(self) -> list[str]:
        """Return names of all existing lore project files (stems)."""
        return [f.stem for f in self._dir.glob("*.md")]

    def create_project(self, name: str) -> None:
        """Create a new blank project if it does not already exist."""
        path = self._dir / f"{name}.md"
        if not path.exists():
            path.write_text(f"# Lore Project: {name}\n\n", encoding="utf-8")

    def save(self, project: str, content: str) -> None:
        """Save text content for *project*."""
        path = self._dir / f"{project}.md"
        path.write_text(content, encoding="utf-8")

    def load(self, project: str) -> str:
        """Load text content for *project*."""
        path = self._dir / f"{project}.md"
        if path.exists():
            return path.read_text(encoding="utf-8")
        return ""
