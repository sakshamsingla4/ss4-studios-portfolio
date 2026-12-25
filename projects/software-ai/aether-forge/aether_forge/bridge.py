"""
aether_forge/bridge.py
======================
SS4 Studios — Aether-Forge Meta-Engine
Architect: Saksham Singla

Eel bridge layer: every function decorated with @eel.expose becomes callable
from the frontend JavaScript as `eel.function_name(args)()`.

This module also runs two background daemon threads:
  • _push_loop()   — pushes agent + telemetry updates to JS on a fixed schedule
  • A mutation-event queue — pushes mutation log entries as they arrive

Design contract (assumed sibling modules):
  - aether_forge.swarm.orchestrator  → MasterOrchestrator (singleton)
  - aether_forge.swarm.registry      → AgentRegistry (singleton)
  - aether_forge.swarm.mutation      → MutationEngine (singleton)
  - aether_forge.telemetry.monitor   → TelemetryMonitor (singleton)
  - aether_forge.lore.forge          → LoreForge (singleton)
  - aether_forge.config              → CONFIG dict / SwarmConfig dataclass

All sibling singletons are imported lazily inside function bodies so that
`bridge.py` can be imported (and Eel exposure registered) before the rest of
the package has fully initialised.
"""

from __future__ import annotations

import logging
import queue
import threading
import time
from typing import Any

import eel

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Internal shared state
# ---------------------------------------------------------------------------

# Queue for mutation events that need to be pushed to JS.
# MutationEngine (or any other caller) enqueues dicts here and the push
# thread drains it.
_mutation_event_queue: queue.Queue[dict] = queue.Queue()

# Flag to stop background threads on shutdown.
_shutdown_event = threading.Event()

# Keep a reference to the running orchestrator task so we can cancel it.
_orchestrator_thread: threading.Thread | None = None


# ---------------------------------------------------------------------------
# Helper: safe Eel push
# ---------------------------------------------------------------------------

def _safe_push(js_func_name: str, payload: Any) -> None:
    """Call a JS-side Eel function, suppressing any errors (e.g. if the
    browser window has not yet connected or has already been closed)."""
    try:
        js_func = getattr(eel, js_func_name)
        js_func(payload)()
    except Exception as exc:  # noqa: BLE001
        logger.debug("Eel push '%s' failed (window may not be ready): %s", js_func_name, exc)


# ---------------------------------------------------------------------------
# Background push thread
# ---------------------------------------------------------------------------

def _push_loop() -> None:
    """Daemon thread that continuously pushes live data to the JS frontend.

    Schedule:
      • Agent list  → every 1 second  (eel.onAgentUpdate)
      • Telemetry   → every 2 seconds (eel.onTelemetryUpdate)
      • Mutations   → as fast as the queue drains (eel.onMutationLog)
    """
    last_telemetry_push = 0.0

    while not _shutdown_event.is_set():
        now = time.monotonic()

        # --- Agent updates (every 1 s) ---
        try:
            agents = get_active_agents()
            for a in agents:
                _safe_push("onAgentUpdate", a)
        except Exception as exc:  # noqa: BLE001
            logger.debug("Agent push error: %s", exc)

        # --- Telemetry updates (every 2 s) ---
        if now - last_telemetry_push >= 2.0:
            try:
                telemetry = get_telemetry()
                _safe_push("onTelemetryUpdate", telemetry)
                last_telemetry_push = now
            except Exception as exc:  # noqa: BLE001
                logger.debug("Telemetry push error: %s", exc)

        # --- Drain mutation event queue ---
        while not _mutation_event_queue.empty():
            try:
                event = _mutation_event_queue.get_nowait()
                _safe_push("onMutationLog", event)
            except queue.Empty:
                break
            except Exception as exc:  # noqa: BLE001
                logger.debug("Mutation push error: %s", exc)

        time.sleep(1.0)


def start_push_thread() -> None:
    """Start the background push thread.  Call once from main.py after
    ``eel.init()`` and before ``eel.start()``."""
    t = threading.Thread(target=_push_loop, name="eel-push-loop", daemon=True)
    t.start()
    logger.info("Eel push thread started.")


# ---------------------------------------------------------------------------
# Public helper: enqueue a mutation event for JS delivery
# ---------------------------------------------------------------------------

def enqueue_mutation_event(event: dict) -> None:
    """Called by MutationEngine to notify the bridge of a new mutation.

    Expected event keys:
        agent_id, iteration, original_prompt_snippet, mutated_prompt_snippet,
        fitness_before, fitness_after, timestamp
    """
    _mutation_event_queue.put(event)


# ===========================================================================
# Eel-exposed functions
# ===========================================================================


# ---------------------------------------------------------------------------
# Swarm control
# ---------------------------------------------------------------------------

@eel.expose
def launch_swarm(goal: str) -> dict:
    """Start the swarm orchestrator for *goal* in a background thread.

    Returns immediately with a status dict so the UI is never blocked.
    """
    global _orchestrator_thread

    if _orchestrator_thread is not None and _orchestrator_thread.is_alive():
        return {"status": "already_running", "goal": goal}

    def _run():
        try:
            from aether_forge.swarm.orchestrator import MasterOrchestrator  # noqa: PLC0415
            orchestrator = MasterOrchestrator.get_instance()
            import asyncio  # noqa: PLC0415
            asyncio.run(orchestrator.run_swarm(goal))
            _safe_push("onSwarmComplete", {"goal": goal, "status": "complete"})
        except Exception as exc:  # noqa: BLE001
            logger.error("Swarm run failed: %s", exc, exc_info=True)
            _safe_push("onSwarmComplete", {"goal": goal, "status": "error", "error": str(exc)})

    _orchestrator_thread = threading.Thread(target=_run, name="swarm-orchestrator", daemon=True)
    _orchestrator_thread.start()
    logger.info("Swarm launched for goal: %s", goal)
    return {"status": "launched", "goal": goal}


@eel.expose
def stop_swarm() -> dict:
    """Gracefully stop all running clone agents."""
    try:
        from aether_forge.swarm.registry import AgentRegistry  # noqa: PLC0415
        registry = AgentRegistry.get_instance()
        stopped = registry.stop_all()
        logger.info("Swarm stopped. %d agents halted.", stopped)
        return {"status": "stopped", "agents_halted": stopped}
    except Exception as exc:  # noqa: BLE001
        logger.error("stop_swarm error: %s", exc)
        return {"status": "error", "detail": str(exc)}


# ---------------------------------------------------------------------------
# Agent queries
# ---------------------------------------------------------------------------

@eel.expose
def get_active_agents() -> list[dict]:
    """Return a list of serialisable dicts for all registered clone agents.

    Each dict contains:
        id, name, status, fitness_score, iteration_count, task_description
    """
    try:
        from aether_forge.swarm.registry import AgentRegistry  # noqa: PLC0415
        registry = AgentRegistry.get_instance()
        agents = registry.get_all_agents()
        return [
            {
                "id": str(agent.id),
                "name": agent.name,
                "status": agent.status,
                "task": str(agent.task.description if agent.task else ""),
                "task_description": str(agent.task.description if agent.task else ""),
                "fitness_score": float(agent.fitness_score or 0.0),
                "iteration_count": int(agent.iteration_count),
                "output": str(agent.output or ""),
            }
            for agent in agents
        ]
    except Exception as exc:  # noqa: BLE001
        logger.debug("get_active_agents error: %s", exc)
        return []


# ---------------------------------------------------------------------------
# Telemetry
# ---------------------------------------------------------------------------

@eel.expose
def get_telemetry() -> dict:
    """Return a telemetry snapshot including system resource usage and swarm
    statistics.
    """
    try:
        from aether_forge.telemetry.monitor import TelemetryMonitor  # noqa: PLC0415
        monitor = TelemetryMonitor.get_instance()
        data = monitor.snapshot()
        cpu = float(data.get("cpu_percent", 0.0))
        ram = float(data.get("memory_percent", 0.0))
        used_mb = float(data.get("memory_used_mb", 0.0))
        total_mb = float(data.get("memory_total_mb", 0.0))
        active = int(data.get("active_clones", 0))
        total = int(data.get("total_clones", 0))
        passed = int(data.get("passed_clones", 0))
        failed = int(data.get("failed_clones", 0))
        avg_fit = float(data.get("average_fitness", 0.0))
    except Exception as exc:  # noqa: BLE001
        logger.debug("get_telemetry error: %s", exc)
        import psutil  # noqa: PLC0415
        vm = psutil.virtual_memory()
        cpu = float(psutil.cpu_percent(interval=None))
        ram = float(vm.percent)
        used_mb = round(vm.used / 1_048_576, 1)
        total_mb = round(vm.total / 1_048_576, 1)
        active, total, passed, failed, avg_fit = 0, 0, 0, 0, 0.0

    return {
        "cpu": cpu,
        "cpu_percent": cpu,
        "ram": ram,
        "ram_percent": ram,
        "memory_percent": ram,
        "ram_used_mb": used_mb,
        "memory_used_mb": used_mb,
        "ram_total_mb": total_mb,
        "memory_total_mb": total_mb,
        "agent_count": active,
        "active_agents": active,
        "active_clones": active,
        "total_clones": total,
        "total_spawned": total,
        "passed_clones": passed,
        "failed_clones": failed,
        "average_fitness": avg_fit,
        "avg_fitness": avg_fit,
        "total_mutations": 0,
    }


# ---------------------------------------------------------------------------
# Mutation log
# ---------------------------------------------------------------------------

@eel.expose
def get_mutation_log() -> list[dict]:
    """Return the full mutation history as a list of event dicts.

    Each dict contains:
        agent_id, iteration, original_prompt_snippet, mutated_prompt_snippet,
        fitness_before, fitness_after, timestamp
    """
    try:
        from aether_forge.swarm.mutation import MutationEngine  # noqa: PLC0415
        engine = MutationEngine.get_instance()
        return engine.get_full_log()
    except Exception as exc:  # noqa: BLE001
        logger.debug("get_mutation_log error: %s", exc)
        return []


# ---------------------------------------------------------------------------
# Lore Forge
# ---------------------------------------------------------------------------

@eel.expose
def forge_lore(project: str, content: str) -> str:
    """Send *content* to LoreForge for AI-powered expansion.

    Args:
        project: The lore project context (used for system prompt framing).
        content: The raw user-supplied lore text to expand.

    Returns:
        AI-expanded lore text as a plain string.
    """
    try:
        from aether_forge.lore.forge import LoreForge  # noqa: PLC0415
        forge = LoreForge.get_instance()
        return forge.expand(project=project, content=content)
    except Exception as exc:  # noqa: BLE001
        logger.error("forge_lore error: %s", exc, exc_info=True)
        return f"[LoreForge error: {exc}]"


@eel.expose
def get_projects() -> list[str]:
    """Return all lore project names currently stored on disk."""
    try:
        from aether_forge.utils.storage import LoreStorage  # noqa: PLC0415
        storage = LoreStorage.get_instance()
        return storage.list_projects()
    except Exception as exc:  # noqa: BLE001
        logger.debug("get_projects error: %s", exc)
        return []


@eel.expose
def create_project(name: str) -> dict:
    """Create a new lore project with the given *name*.

    Returns a dict with ``status`` and ``name``.
    """
    if not name or not name.strip():
        return {"status": "error", "detail": "Project name cannot be empty."}
    name = name.strip()
    try:
        from aether_forge.utils.storage import LoreStorage  # noqa: PLC0415
        storage = LoreStorage.get_instance()
        storage.create_project(name)
        logger.info("Created lore project: %s", name)
        return {"status": "created", "name": name}
    except Exception as exc:  # noqa: BLE001
        logger.error("create_project error: %s", exc)
        return {"status": "error", "detail": str(exc)}


@eel.expose
def save_lore(project: str, content: str) -> dict:
    """Persist *content* for the given lore *project*.

    Returns a dict with ``status``.
    """
    try:
        from aether_forge.utils.storage import LoreStorage  # noqa: PLC0415
        storage = LoreStorage.get_instance()
        storage.save(project=project, content=content)
        return {"status": "saved", "project": project}
    except Exception as exc:  # noqa: BLE001
        logger.error("save_lore error: %s", exc)
        return {"status": "error", "detail": str(exc)}


@eel.expose
def load_lore(project: str) -> str:
    """Load and return the saved lore content for *project*.

    Returns the content string, or an empty string if not found.
    """
    try:
        from aether_forge.utils.storage import LoreStorage  # noqa: PLC0415
        storage = LoreStorage.get_instance()
        return storage.load(project=project)
    except Exception as exc:  # noqa: BLE001
        logger.error("load_lore error: %s", exc)
        return ""


# ---------------------------------------------------------------------------
# Swarm configuration
# ---------------------------------------------------------------------------

@eel.expose
def get_swarm_config() -> dict:
    """Return the current swarm configuration.

    Keys:
        max_agents (int), fitness_threshold (float), max_mutations (int)
    """
    try:
        from aether_forge.config import get_swarm_config as _cfg  # noqa: PLC0415
        return _cfg()
    except Exception as exc:  # noqa: BLE001
        logger.debug("get_swarm_config error: %s", exc)
        # Sensible defaults if config module is not yet wired.
        return {
            "max_agents": 8,
            "fitness_threshold": 0.80,
            "max_mutations": 5,
        }


@eel.expose
def set_swarm_config(config: dict) -> dict:
    """Update the swarm configuration.

    Accepted keys: ``max_agents``, ``fitness_threshold``, ``max_mutations``.
    Unknown keys are silently ignored.

    Returns a dict with ``status`` and the applied ``config``.
    """
    allowed_keys = {"max_agents", "fitness_threshold", "max_mutations"}
    sanitised = {k: v for k, v in config.items() if k in allowed_keys}

    # Basic type coercion for safety.
    if "max_agents" in sanitised:
        sanitised["max_agents"] = int(sanitised["max_agents"])
    if "fitness_threshold" in sanitised:
        sanitised["fitness_threshold"] = float(sanitised["fitness_threshold"])
    if "max_mutations" in sanitised:
        sanitised["max_mutations"] = int(sanitised["max_mutations"])

    try:
        from aether_forge.config import update_swarm_config  # noqa: PLC0415
        update_swarm_config(sanitised)
        logger.info("Swarm config updated: %s", sanitised)
        return {"status": "updated", "config": sanitised}
    except Exception as exc:  # noqa: BLE001
        logger.error("set_swarm_config error: %s", exc)
        return {"status": "error", "detail": str(exc)}


# ---------------------------------------------------------------------------
# Shutdown hook
# ---------------------------------------------------------------------------

def shutdown() -> None:
    """Signal the push thread to stop.  Call from the Eel close_callback."""
    _shutdown_event.set()
    logger.info("Bridge shutdown initiated.")
