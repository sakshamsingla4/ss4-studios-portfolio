# =============================================================================
# SS4 Studios — Aether-Forge Meta-Engine
# aether_forge/lore/forge.py — Omniverse Knowledge & Lore Forge (Module 4)
# =============================================================================
# LoreForge manages the persistent world-building, multiverse canon, and
# technical memory for the meta-engine. It allows agents to retrieve relevant
# lore snippets to anchor generation and store newly minted concepts.
#
# Key Features:
#   • Semantic and full-text keyword retrieval
#   • Ingestion with automated tag extraction and categorization
#   • In-memory LRU cache + SQLite storage backing
#   • Cross-universe consistency checks
# =============================================================================

from __future__ import annotations

import asyncio
import dataclasses
import json
import logging
import re
import time
import uuid
from typing import Any

from aether_forge.config import LORE_CACHE_SIZE
from aether_forge.utils.llm import llm_chat
from aether_forge.utils.logger import get_logger
from aether_forge.utils.storage import SQLiteStore

log: logging.Logger = get_logger(__name__)


@dataclasses.dataclass
class LoreEntry:
    """
    A single atom of lore, canon, or architectural knowledge.

    Attributes
    ----------
    id         : Unique identifier.
    source     : Provenance (e.g., project name, novel title, doc link).
    content    : Full textual lore description or canon rule.
    tags       : Set of semantic keywords.
    created_at : Unix timestamp.
    """
    id:         str       = dataclasses.field(default_factory=lambda: str(uuid.uuid4()))
    source:     str       = "omniverse"
    content:    str       = ""
    tags:       list[str] = dataclasses.field(default_factory=list)
    created_at: float     = dataclasses.field(default_factory=time.time)

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


class LoreForge:
    """
    Omniverse Knowledge & Lore Forge (Module 4).

    Provides an extensible repository for persistent world-building lore,
    creative canon, and system constraints. Supports querying, automated tag
    enrichment, and creative expansion generation.
    """

    _instance: "LoreForge | None" = None

    def __init__(self) -> None:
        self._cache: dict[str, LoreEntry] = {}
        self._lock: asyncio.Lock = asyncio.Lock()

    @classmethod
    def instance(cls) -> "LoreForge":
        """Singleton accessor."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @classmethod
    def get_instance(cls) -> "LoreForge":
        """Alias for instance() expected by bridge."""
        return cls.instance()

    def expand(self, project: str, content: str) -> str:
        """Synchronous wrapper for expand_canon expected by bridge."""
        loop = asyncio.new_event_loop()
        try:
            return loop.run_until_complete(self.expand_canon(topic=project, context=content))
        finally:
            loop.close()

    # ---------------------------------------------------------------------------
    # Ingestion & Enrichment
    # ---------------------------------------------------------------------------

    async def _extract_tags(self, content: str) -> list[str]:
        """Use LLM to extract semantic metadata tags from lore text."""
        tag_prompt = (
            "Analyze the following lore or worldbuilding snippet. "
            "Extract 3 to 5 precise thematic tags or entity names. "
            "Return ONLY a JSON array of strings (e.g., [\"cybernetics\", \"faction:void\", \"sector-4\"])."
        )
        try:
            raw = await llm_chat(
                messages=[
                    {"role": "system", "content": tag_prompt},
                    {"role": "user",   "content": content},
                ],
                temperature=0.2,
                max_tokens=128,
            )
            match = re.search(r"\[[\s\S]+?\]", raw)
            if match:
                tags = json.loads(match.group())
                if isinstance(tags, list):
                    return [str(t).strip().lower() for t in tags]
        except Exception as exc:
            log.debug("Automated tag extraction bypassed: %s", exc)

        # Fallback heuristic tagging
        words = re.findall(r"\b[A-Z][a-z]{3,}\b", content)
        return list(set(w.lower() for w in words[:5])) or ["general", "canon"]

    async def ingest_async(self, source: str, content: str, tags: list[str] | None = None) -> str:
        """
        Async ingestion of a new lore item.
        Generates tags if not provided, updates cache and persists to SQLite.
        """
        if not tags:
            tags = await self._extract_tags(content)

        entry = LoreEntry(
            id=str(uuid.uuid4()),
            source=source,
            content=content.strip(),
            tags=tags,
            created_at=time.time(),
        )

        async with self._lock:
            # Maintain cache size limit
            if len(self._cache) >= LORE_CACHE_SIZE:
                # Evict oldest
                oldest_key = next(iter(self._cache))
                del self._cache[oldest_key]
            self._cache[entry.id] = entry

        try:
            store = await SQLiteStore.get()
            await store.save_lore_entry(entry.to_dict())
            log.info("Ingested lore entry %s (source=%s, tags=%s)", entry.id[:8], source, tags)
        except Exception as exc:
            log.warning("Failed to persist lore entry to SQLite: %s", exc)

        return entry.id

    def ingest(self, source: str, content: str) -> str:
        """Synchronous wrapper for Eel UI calls."""
        try:
            loop = asyncio.get_running_loop()
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                return pool.submit(asyncio.run, self.ingest_async(source, content)).result()
        except RuntimeError:
            return asyncio.run(self.ingest_async(source, content))

    # ---------------------------------------------------------------------------
    # Query & Retrieval
    # ---------------------------------------------------------------------------

    async def query_async(self, query: str, limit: int = 10) -> list[dict[str, Any]]:
        """
        Search lore using combined in-memory matching and SQLite keyword lookup.
        """
        query_lower = query.lower()
        results: list[dict[str, Any]] = []
        seen_ids: set[str] = set()

        # 1. Search in-memory cache
        for entry in self._cache.values():
            if query_lower in entry.content.lower() or any(query_lower in t for t in entry.tags):
                results.append(entry.to_dict())
                seen_ids.add(entry.id)
                if len(results) >= limit:
                    return results

        # 2. Search database
        try:
            store = await SQLiteStore.get()
            db_rows = await store.search_lore(query, limit=limit)
            for row in db_rows:
                if row["id"] not in seen_ids:
                    results.append(row)
                    seen_ids.add(row["id"])
                    if len(results) >= limit:
                        break
        except Exception as exc:
            log.warning("DB lore query encountered error: %s", exc)

        return results

    def query(self, query: str, limit: int = 10) -> list[dict[str, Any]]:
        """Synchronous query helper for Eel endpoint."""
        try:
            loop = asyncio.get_running_loop()
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                return pool.submit(asyncio.run, self.query_async(query, limit=limit)).result()
        except RuntimeError:
            return asyncio.run(self.query_async(query, limit=limit))

    # ---------------------------------------------------------------------------
    # Creative Lore Expansion
    # ---------------------------------------------------------------------------

    async def expand_canon(self, topic: str, context: str = "") -> str:
        """
        Use the swarm's creative capability to forge new canon lore for a topic.
        """
        system = (
            "You are the Omniverse Lore Forge Master for SS4 Studios. "
            "Forge immersive, deep, logically consistent science-fiction / fantasy lore "
            "adhering to high literary standards. Ensure unique terminology and world rules."
        )
        user = f"TOPIC: {topic}\nADDITIONAL CONTEXT: {context}\n\nGenerate authoritative canon entry."

        expanded = await llm_chat(
            messages=[
                {"role": "system", "content": system},
                {"role": "user",   "content": user},
            ],
            temperature=0.75,
            max_tokens=1024,
        )
        # Automatically ingest generated canon
        await self.ingest_async(source=f"forge:{topic}", content=expanded)
        return expanded
