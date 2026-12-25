# =============================================================================
# SS4 Studios — Aether-Forge Meta-Engine
# aether_forge/telemetry/monitor.py — Local Telemetry & Swarm Dashboard (Mod 5)
# =============================================================================
# TelemetryMonitor records real-time host resource metrics (CPU, memory, disk),
# swarm performance indicators (active clones, mutation cycles, fitness averages),
# and broadcasts snapshots to the Eel web client.
# =============================================================================

from __future__ import annotations

import asyncio
import dataclasses
import logging
import os
import platform
import time
from typing import Any

try:
    import psutil  # type: ignore
except ImportError:
    psutil = None

from aether_forge.config import TELEMETRY_INTERVAL_SECONDS
from aether_forge.swarm.registry import CloneRegistry
from aether_forge.utils.logger import get_logger
from aether_forge.utils.storage import SQLiteStore

log: logging.Logger = get_logger(__name__)


@dataclasses.dataclass
class TelemetrySnapshot:
    """
    Point-in-time metrics sample for the Swarm Dashboard.
    """
    timestamp:         float
    cpu_percent:       float
    memory_percent:    float
    memory_used_mb:    float
    memory_total_mb:   float
    active_clones:     int
    total_clones:      int
    passed_clones:     int
    failed_clones:     int
    average_fitness:   float
    system_os:         str
    python_version:    str

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


class TelemetryMonitor:
    """
    Local Telemetry & Swarm Dashboard Service.

    Maintains a rolling window of system and agent performance metrics.
    Exposes synchronous snapshot() for Eel RPC and async background loop
    for scheduled event recording.
    """

    _instance: "TelemetryMonitor | None" = None

    def __init__(self, registry: CloneRegistry | None = None) -> None:
        self.registry: CloneRegistry = registry or CloneRegistry.instance()
        self._history: list[dict[str, Any]] = []
        self._max_history: int = 120  # keep up to 120 historical ticks in-memory
        self._is_running: bool = False
        self._task: asyncio.Task | None = None

    @classmethod
    def instance(cls) -> "TelemetryMonitor":
        """Singleton accessor."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @classmethod
    def get_instance(cls) -> "TelemetryMonitor":
        """Alias for instance() expected by bridge."""
        return cls.instance()

    def _collect_hardware_metrics(self) -> tuple[float, float, float, float]:
        """
        Query system CPU and memory usage using psutil.
        Falls back to safe defaults if psutil is unavailable.
        """
        if psutil is not None:
            try:
                cpu = psutil.cpu_percent(interval=None)
                mem = psutil.virtual_memory()
                used_mb = mem.used / (1024 * 1024)
                total_mb = mem.total / (1024 * 1024)
                return float(cpu), float(mem.percent), round(used_mb, 1), round(total_mb, 1)
            except Exception as exc:
                log.debug("psutil query failed: %s", exc)

        return 0.0, 0.0, 0.0, 0.0

    def snapshot(self) -> dict[str, Any]:
        """
        Generate an instantaneous telemetry snapshot dict for UI consumption.
        """
        cpu, mem_pct, mem_used, mem_total = self._collect_hardware_metrics()

        all_agents = self.registry.all_agents()
        active = self.registry.active_agents()
        passed = self.registry.passed_agents()
        failed = self.registry.failed_agents()

        scores = [a.fitness_score for a in all_agents if a.fitness_score is not None]
        avg_fitness = round(sum(scores) / len(scores), 4) if scores else 0.0

        snap = TelemetrySnapshot(
            timestamp        = time.time(),
            cpu_percent      = cpu,
            memory_percent   = mem_pct,
            memory_used_mb   = mem_used,
            memory_total_mb  = mem_total,
            active_clones    = len(active),
            total_clones     = len(all_agents),
            passed_clones    = len(passed),
            failed_clones    = len(failed),
            average_fitness  = avg_fitness,
            system_os        = f"{platform.system()} {platform.release()}",
            python_version   = platform.python_version(),
        )

        data = snap.to_dict()
        self._history.append(data)
        if len(self._history) > self._max_history:
            self._history.pop(0)

        return data

    def get_history(self) -> list[dict[str, Any]]:
        """Return rolling history of snapshots."""
        return list(self._history)

    async def start_loop(self) -> None:
        """Background coroutine logging periodic telemetry snapshots to SQLite."""
        self._is_running = True
        log.info("TelemetryMonitor periodic background loop started.")

        while self._is_running:
            try:
                data = self.snapshot()
                store = await SQLiteStore.get()
                await store.record_telemetry_event("metric_tick", data)
            except Exception as exc:
                log.debug("Telemetry tick error: %s", exc)

            await asyncio.sleep(TELEMETRY_INTERVAL_SECONDS)

    def stop_loop(self) -> None:
        """Halt the background monitoring loop."""
        self._is_running = False
        if self._task:
            self._task.cancel()
            self._task = None
        log.info("TelemetryMonitor periodic loop halted.")
