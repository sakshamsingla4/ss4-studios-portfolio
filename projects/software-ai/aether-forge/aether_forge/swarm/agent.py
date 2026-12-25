# =============================================================================
# SS4 Studios — Aether-Forge Meta-Engine
# aether_forge/swarm/agent.py — Base Agent / Clone class (Module: agent)
# =============================================================================
# CloneAgent is the fundamental unit of the Aether-Forge swarm.
# Each clone holds its own system prompt, task assignment, execution state,
# and fitness history.  The run() method calls the local LLM and returns the
# response.
# =============================================================================

from __future__ import annotations

import asyncio
import dataclasses
import logging
import time
import uuid
from enum import Enum
from typing import Any

from aether_forge.config import DEFAULT_LLM_MODEL, LLM_TEMPERATURE, LLM_MAX_TOKENS
from aether_forge.utils.logger import get_logger
from aether_forge.utils.llm import LLMProvider

log: logging.Logger = get_logger(__name__)


# ===========================================================================
# AgentStatus — lifecycle state machine
# ===========================================================================

class AgentStatus(str, Enum):
    """
    Lifecycle states of a CloneAgent:

        idle       — created, not yet dispatched
        running    — currently executing the LLM call
        done       — LLM call returned a result
        evaluating — fitness evaluator is scoring the output
        mutating   — mutation engine is rewriting the prompt
        passed     — fitness score above threshold; task complete
        failed     — exhausted all evolution iterations without passing
        error      — unexpected exception during run()
    """
    IDLE       = "idle"
    RUNNING    = "running"
    DONE       = "done"
    EVALUATING = "evaluating"
    MUTATING   = "mutating"
    PASSED     = "passed"
    FAILED     = "failed"
    ERROR      = "error"


# ===========================================================================
# SubTask — lightweight task descriptor
# ===========================================================================

@dataclasses.dataclass
class SubTask:
    """
    A single atomic unit of work produced by decompose_goal().

    Attributes
    ----------
    id          : Unique identifier (UUID4 string).
    goal_id     : ID of the parent goal this task belongs to.
    description : Natural-language description of what the clone must do.
    index       : Zero-based position within the parent goal's task list.
    status      : Current lifecycle status (mirrors AgentStatus semantics).
    created_at  : Unix timestamp of creation.
    """
    id:          str   = dataclasses.field(default_factory=lambda: str(uuid.uuid4()))
    goal_id:     str   = dataclasses.field(default_factory=lambda: str(uuid.uuid4()))
    description: str   = ""
    index:       int   = 0
    status:      str   = "pending"
    created_at:  float = dataclasses.field(default_factory=time.time)

    def to_dict(self) -> dict[str, Any]:
        """Serialise to a JSON-compatible dict."""
        return dataclasses.asdict(self)


# ===========================================================================
# CloneAgent — the core swarm unit
# ===========================================================================

@dataclasses.dataclass
class CloneAgent:
    """
    A single clone agent in the Aether-Forge swarm.

    Each CloneAgent is assigned one SubTask, carries its own system_prompt
    (which the mutation engine may rewrite between iterations), and tracks
    its full execution history.

    Attributes
    ----------
    id              : Unique UUID4 string.
    name            : Human-readable name (e.g. "Clone-7-forge-task-2").
    system_prompt   : The instruction prefix sent to the LLM before user input.
    task            : The SubTask this clone is responsible for.
    status          : Current AgentStatus (string value).
    output          : The last raw LLM output (None before first run).
    fitness_score   : Latest fitness score (0.0–1.0, None before evaluation).
    iteration_count : How many times this clone has been run + evaluated.
    created_at      : Unix timestamp of instantiation.
    last_run_at     : Unix timestamp of the most recent run() call (None if never run).
    model           : LLM model identifier to use for inference.
    temperature     : Sampling temperature override for this clone.
    max_tokens      : Token generation limit override for this clone.
    """

    id:              str            = dataclasses.field(default_factory=lambda: str(uuid.uuid4()))
    name:            str            = "clone"
    system_prompt:   str            = ""
    task:            SubTask        = dataclasses.field(default_factory=SubTask)
    status:          str            = AgentStatus.IDLE.value
    output:          str | None     = None
    fitness_score:   float | None   = None
    iteration_count: int            = 0
    created_at:      float          = dataclasses.field(default_factory=time.time)
    last_run_at:     float | None   = None
    model:           str            = DEFAULT_LLM_MODEL
    temperature:     float          = LLM_TEMPERATURE
    max_tokens:      int            = LLM_MAX_TOKENS

    # ------------------------------------------------------------------
    # Core execution method
    # ------------------------------------------------------------------

    async def run(self, input_text: str) -> str:
        """
        Call the local LLM and return its response.

        The method:
        1. Sets status → RUNNING and records the start timestamp.
        2. Builds the message list: system_prompt (if any) + user input.
        3. Dispatches to LLMProvider.chat() (which uses OllamaAdapter or
           LlamaCppAdapter depending on what is available).
        4. Stores the raw output and increments iteration_count.
        5. Sets status → DONE on success or ERROR on exception.

        Parameters
        ----------
        input_text : The user/task prompt text sent to the model.

        Returns
        -------
        str — The model's generated response.

        Raises
        ------
        RuntimeError — if the LLM backend is unavailable.
        Exception    — any other unexpected inference error (also sets status=ERROR).
        """
        log.info("Agent %s (%s) run() — iteration %d", self.name, self.id[:8], self.iteration_count)
        self.status      = AgentStatus.RUNNING.value
        self.last_run_at = time.time()

        messages: list[dict[str, str]] = []

        # Inject the system prompt if one is set
        if self.system_prompt:
            messages.append({"role": "system", "content": self.system_prompt})

        # Add the user-provided input
        messages.append({"role": "user", "content": input_text})

        try:
            provider = await LLMProvider.get()
            response = await provider.chat(
                messages    = messages,
                model       = self.model,
                temperature = self.temperature,
                max_tokens  = self.max_tokens,
            )
            self.output          = response
            self.iteration_count += 1
            self.status          = AgentStatus.DONE.value
            log.info(
                "Agent %s run() complete — %d chars output", self.name, len(response)
            )
            return response

        except Exception as exc:
            self.status = AgentStatus.ERROR.value
            log.exception("Agent %s run() raised: %s", self.name, exc)
            raise

    # ------------------------------------------------------------------
    # Serialisation helpers
    # ------------------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        """
        Return a JSON-serialisable dict representation.
        Nested SubTask is also converted via its own to_dict().
        """
        return {
            "id":              self.id,
            "name":            self.name,
            "system_prompt":   self.system_prompt,
            "task":            self.task.to_dict(),
            "status":          self.status,
            "output":          self.output,
            "fitness_score":   self.fitness_score,
            "iteration_count": self.iteration_count,
            "created_at":      self.created_at,
            "last_run_at":     self.last_run_at,
            "model":           self.model,
            "temperature":     self.temperature,
            "max_tokens":      self.max_tokens,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CloneAgent":
        """Reconstruct a CloneAgent from a serialised dict (e.g. from DB)."""
        task_data = data.pop("task", {})
        agent     = cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})
        agent.task = SubTask(**{k: v for k, v in task_data.items() if k in SubTask.__dataclass_fields__})
        return agent

    def __repr__(self) -> str:
        return (
            f"CloneAgent(id={self.id[:8]}, name={self.name!r}, "
            f"status={self.status!r}, score={self.fitness_score})"
        )
