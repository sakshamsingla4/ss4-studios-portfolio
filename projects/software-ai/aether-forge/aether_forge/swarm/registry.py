# =============================================================================
# SS4 Studios — Aether-Forge Meta-Engine
# aether_forge/swarm/registry.py — Agent registry / active-clone tracker
# =============================================================================
# CloneRegistry is a thread-safe, in-memory + persistent registry of every
# CloneAgent the orchestrator has ever instantiated.
#
# It acts as a single source of truth for:
#   • Looking up agents by ID
#   • Iterating over active / completed / failed agents
#   • Persisting agent state to SQLite via SQLiteStore
# =============================================================================

from __future__ import annotations

import asyncio
import logging
import threading
import time
from typing import Iterator

from aether_forge.swarm.agent import CloneAgent, AgentStatus
from aether_forge.utils.logger import get_logger
from aether_forge.utils.storage import SQLiteStore

log: logging.Logger = get_logger(__name__)


class CloneRegistry:
    """
    Singleton in-memory registry for all CloneAgent instances.

    Thread-safety is achieved via a threading.Lock that guards all mutations.
    The registry is backed by SQLite so agents survive restarts.

    Usage::

        registry = CloneRegistry.instance()
        await registry.register(agent)
        agent = registry.get(agent_id)
        all_agents = registry.all_agents()
    """

    _singleton: "CloneRegistry | None" = None

    def __init__(self) -> None:
        # In-memory map: agent_id -> CloneAgent
        self._agents: dict[str, CloneAgent] = {}
        # Thread-safe lock protecting all dict mutations
        self._lock: threading.Lock = threading.Lock()

    @classmethod
    def instance(cls) -> "CloneRegistry":
        """Return the process-wide singleton, creating it if necessary."""
        if cls._singleton is None:
            cls._singleton = cls()
        return cls._singleton

    @classmethod
    def get_instance(cls) -> "CloneRegistry":
        """Alias for instance() expected by bridge."""
        return cls.instance()

    def get_all_agents(self) -> list[CloneAgent]:
        """Alias for all_agents()."""
        return self.all_agents()

    def stop_all(self) -> int:
        """Halt all active agents, marking them IDLE or DONE."""
        count = 0
        with self._lock:
            for agent in self._agents.values():
                if agent.status in (AgentStatus.RUNNING.value, AgentStatus.MUTATING.value, AgentStatus.EVALUATING.value):
                    agent.status = AgentStatus.IDLE.value
                    count += 1
        return count

    # ------------------------------------------------------------------
    # Registration & update
    # ------------------------------------------------------------------

    async def register(self, agent: CloneAgent) -> None:
        """
        Add *agent* to the registry and persist it to SQLite.

        If an agent with the same ID is already registered, it is overwritten
        (last-write-wins).
        """
        with self._lock:
            self._agents[agent.id] = agent
        log.info("Registered agent %s (%s)", agent.name, agent.id[:8])
        await self._persist(agent)

    async def update(self, agent: CloneAgent) -> None:
        """
        Update an existing agent's state and flush the change to SQLite.
        Raises KeyError if the agent is not registered.
        """
        with self._lock:
            if agent.id not in self._agents:
                raise KeyError(f"Agent {agent.id} is not registered.")
            self._agents[agent.id] = agent
        await self._persist(agent)

    async def deregister(self, agent_id: str) -> None:
        """Remove an agent from the in-memory registry (does NOT delete from DB)."""
        with self._lock:
            if agent_id in self._agents:
                del self._agents[agent_id]
                log.info("Deregistered agent %s", agent_id[:8])

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------

    def get(self, agent_id: str) -> CloneAgent | None:
        """Return the agent with *agent_id*, or None if not found."""
        with self._lock:
            return self._agents.get(agent_id)

    def all_agents(self) -> list[CloneAgent]:
        """Return a snapshot list of all registered agents."""
        with self._lock:
            return list(self._agents.values())

    def active_agents(self) -> list[CloneAgent]:
        """Return agents whose status is RUNNING or EVALUATING."""
        active_statuses = {AgentStatus.RUNNING.value, AgentStatus.EVALUATING.value}
        return [a for a in self._agents.values() if a.status in active_statuses]

    def passed_agents(self) -> list[CloneAgent]:
        """Return agents that have reached PASSED status."""
        return [a for a in self._agents.values() if a.status == AgentStatus.PASSED.value]

    def failed_agents(self) -> list[CloneAgent]:
        """Return agents that have reached FAILED status."""
        return [a for a in self._agents.values() if a.status == AgentStatus.FAILED.value]

    def agents_for_task(self, task_id: str) -> list[CloneAgent]:
        """Return all agents assigned to *task_id*."""
        return [a for a in self._agents.values() if a.task.id == task_id]

    def __len__(self) -> int:
        return len(self._agents)

    def __iter__(self) -> Iterator[CloneAgent]:
        return iter(list(self._agents.values()))

    # ------------------------------------------------------------------
    # Persistence helpers
    # ------------------------------------------------------------------

    async def _persist(self, agent: CloneAgent) -> None:
        """Write agent state to SQLite (fire-and-forget within the registry)."""
        try:
            store = await SQLiteStore.get()
            data  = agent.to_dict()
            # Flatten nested task ID for the DB column
            data["task_id"] = agent.task.id
            await store.upsert_agent(data)
        except Exception as exc:
            # Persistence failure should never crash the swarm
            log.warning("Failed to persist agent %s: %s", agent.id[:8], exc)

    async def reload_from_db(self) -> None:
        """
        Re-hydrate the in-memory registry from SQLite.
        Call this once at startup to restore agents from a previous session.
        """
        store  = await SQLiteStore.get()
        rows   = await store.list_agents()
        loaded = 0
        with self._lock:
            for row in rows:
                try:
                    agent = CloneAgent.from_dict(dict(row))
                    self._agents[agent.id] = agent
                    loaded += 1
                except Exception as exc:
                    log.warning("Could not restore agent row: %s", exc)
        log.info("Registry loaded %d agents from DB", loaded)

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------

    def statistics(self) -> dict[str, int]:
        """Return a count of agents in each status category."""
        counts: dict[str, int] = {}
        for agent in self._agents.values():
            counts[agent.status] = counts.get(agent.status, 0) + 1
        return counts


# Alias for compatibility with bridge
AgentRegistry = CloneRegistry
