# =============================================================================
# SS4 Studios — Aether-Forge Meta-Engine
# aether_forge/swarm/mutation.py — Prompt Evolution & Mutation Engine (Module 3)
# =============================================================================
# MutationEngine applies evolutionary prompt optimization to CloneAgents.
# When an agent fails a fitness evaluation, the MutationEngine uses an LLM
# meta-prompt to analyze the failure reason and generate an improved, mutated
# system prompt or user prompt.
#
# Key methods:
#   mutate_prompt(original_prompt, failure_reason, iteration) -> str
#   evolve(task, agent, max_iterations=5) -> EvolutionLog
# =============================================================================

from __future__ import annotations

import asyncio
import dataclasses
import logging
import time
import uuid
from typing import Any

from aether_forge.config import MAX_EVOLUTION_ITERATIONS, FITNESS_PASS_THRESHOLD
from aether_forge.swarm.agent import CloneAgent, AgentStatus, SubTask
from aether_forge.swarm.fitness import FitnessEvaluator, FitnessResult
from aether_forge.utils.llm import llm_chat
from aether_forge.utils.logger import get_logger
from aether_forge.utils.storage import SQLiteStore

log: logging.Logger = get_logger(__name__)


# ===========================================================================
# Data models
# ===========================================================================

@dataclasses.dataclass
class MutationRecord:
    """
    A single iteration step within an evolutionary run.

    Attributes
    ----------
    iteration       : Iteration index (1-based).
    original_prompt : The system/user prompt before mutation.
    mutated_prompt  : The rewritten prompt produced by LLM meta-optimization.
    failure_reason  : Feedback from fitness evaluation triggering this mutation.
    fitness_before  : Fitness score before this iteration.
    fitness_after   : Fitness score achieved after testing the mutated prompt.
    output          : Output text generated with mutated prompt.
    passed          : Whether this iteration passed the fitness threshold.
    timestamp       : Unix timestamp.
    """
    iteration:       int
    original_prompt: str
    mutated_prompt:  str
    failure_reason:  str
    fitness_before:  float
    fitness_after:   float
    output:          str
    passed:          bool
    timestamp:       float = dataclasses.field(default_factory=time.time)

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


@dataclasses.dataclass
class EvolutionLog:
    """
    Comprehensive history of an agent's evolutionary adaptation cycle.

    Attributes
    ----------
    id              : Unique log identifier.
    agent_id        : The CloneAgent identifier.
    task_id         : Associated SubTask identifier.
    success         : Whether the agent successfully passed within max_iterations.
    iterations      : Total count of mutation cycles performed.
    initial_score   : Baseline fitness score.
    final_score     : Final fitness score achieved.
    history         : Ordered list of MutationRecord steps.
    created_at      : Unix timestamp.
    """
    id:            str                  = dataclasses.field(default_factory=lambda: str(uuid.uuid4()))
    agent_id:      str                  = ""
    task_id:       str                  = ""
    success:       bool                 = False
    iterations:    int                  = 0
    initial_score: float                = 0.0
    final_score:   float                = 0.0
    history:       list[MutationRecord] = dataclasses.field(default_factory=list)
    created_at:    float                = dataclasses.field(default_factory=time.time)

    def to_dict(self) -> dict[str, Any]:
        d = dataclasses.asdict(self)
        d["history"] = [rec.to_dict() for rec in self.history]
        return d


# ===========================================================================
# MutationEngine
# ===========================================================================

class MutationEngine:
    """
    Autonomous evolutionary prompt optimizer.

    Analyses output failures from FitnessEvaluator and guides the prompt
    refinement loop using LLM meta-prompting until the agent satisfies
    all fitness criteria or exhausts max_iterations.
    """

    _instance: "MutationEngine | None" = None

    @classmethod
    def get_instance(cls) -> "MutationEngine":
        """Singleton accessor."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self, evaluator: FitnessEvaluator | None = None) -> None:
        self.evaluator: FitnessEvaluator = evaluator or FitnessEvaluator()
        self._all_logs: list[dict[str, Any]] = []

    def get_full_log(self) -> list[dict[str, Any]]:
        """Return history of all mutation events."""
        return list(self._all_logs)

    async def mutate_prompt(
        self,
        original_prompt: str,
        failure_reason: str,
        iteration: int,
    ) -> str:
        """
        Synthesize an improved prompt given the previous failure context.

        Parameters
        ----------
        original_prompt : The existing prompt string.
        failure_reason  : Evaluator failure explanation.
        iteration       : The current iteration count.

        Returns
        -------
        str — The newly evolved prompt.
        """
        log.info("Mutating prompt at iteration %d due to: %s", iteration, failure_reason)

        meta_system = (
            "You are an expert Prompt Evolution & Genetic Optimizer AI. "
            "Your role is to iteratively refine prompts based on strict automated evaluation failures. "
            "Examine the original prompt and the failure reasons. Rewrite the prompt so it clearly instructs "
            "the LLM to avoid the observed errors, adhere to required formatting, and ensure high logic fidelity. "
            "Return ONLY the refined prompt text without conversational preamble or markdown code fencing."
        )

        meta_user = (
            f"ITERATION: {iteration}\n"
            f"PREVIOUS PROMPT:\n{original_prompt}\n\n"
            f"EVALUATION CRITIQUE / FAILURE REASONS:\n{failure_reason}\n\n"
            "Generate an evolved prompt that rectifies these exact deficiencies."
        )

        try:
            mutated = await llm_chat(
                messages=[
                    {"role": "system", "content": meta_system},
                    {"role": "user",   "content": meta_user},
                ],
                temperature=0.6,
                max_tokens=1024,
            )
            cleaned = mutated.strip()
            # Remove enclosing quotes or triple quotes if the model wrapped it
            if cleaned.startswith(('"""', "'''")) and cleaned.endswith(('"""', "'''")):
                cleaned = cleaned[3:-3].strip()
            return cleaned or original_prompt
        except Exception as exc:
            log.warning("Mutation LLM call failed: %s; falling back to heuristic amendment", exc)
            # Heuristic fallback mutation
            return (
                f"{original_prompt}\n\n"
                f"[IMPORTANT DIRECTIVE]: Please ensure full compliance with formatting and logic. "
                f"Specifically fix: {failure_reason}"
            )

    async def evolve(
        self,
        task: SubTask,
        agent: CloneAgent,
        max_iterations: int = MAX_EVOLUTION_ITERATIONS,
    ) -> EvolutionLog:
        """
        Execute the full evolutionary loop for a clone agent on a subtask:
        1. Run agent with current prompt.
        2. Evaluate output fitness.
        3. If fitness >= threshold, agent passes.
        4. If below threshold, mutate prompt and retry up to max_iterations.

        Parameters
        ----------
        task           : The SubTask to solve.
        agent          : The CloneAgent running the task.
        max_iterations : Upper bound on mutation cycles.

        Returns
        -------
        EvolutionLog — Complete log of prompt evolution and score trajectories.
        """
        log.info(
            "Starting prompt evolution for agent %s on task %s (max %d iterations)",
            agent.name, task.id[:8], max_iterations
        )

        evo_log = EvolutionLog(agent_id=agent.id, task_id=task.id)
        current_prompt = agent.system_prompt or task.description

        # First evaluation / baseline
        agent.status = AgentStatus.RUNNING.value
        output = await agent.run(task.description)
        fit_res: FitnessResult = await self.evaluator.evaluate(task, output, agent_id=agent.id)

        evo_log.initial_score = fit_res.score
        agent.fitness_score = fit_res.score

        if fit_res.passed:
            agent.status = AgentStatus.PASSED.value
            evo_log.success = True
            evo_log.final_score = fit_res.score
            evo_log.iterations = 1
            log.info("Agent %s passed baseline fitness on first attempt (score=%.3f)", agent.name, fit_res.score)
            return evo_log

        # Evolutionary mutation loop
        score_before = fit_res.score
        last_failure = fit_res.failure_reason or "Output did not satisfy fitness threshold."

        for iteration in range(1, max_iterations + 1):
            agent.status = AgentStatus.MUTATING.value
            log.info("Agent %s: Mutation iteration %d/%d", agent.name, iteration, max_iterations)

            # Mutate the prompt
            mutated_prompt = await self.mutate_prompt(current_prompt, last_failure, iteration)
            agent.system_prompt = mutated_prompt

            # Re-run agent with new mutated prompt
            agent.status = AgentStatus.RUNNING.value
            output = await agent.run(task.description)

            # Re-evaluate
            agent.status = AgentStatus.EVALUATING.value
            fit_res = await self.evaluator.evaluate(task, output, agent_id=agent.id)
            agent.fitness_score = fit_res.score

            rec = MutationRecord(
                iteration       = iteration,
                original_prompt = current_prompt,
                mutated_prompt  = mutated_prompt,
                failure_reason  = last_failure,
                fitness_before  = score_before,
                fitness_after   = fit_res.score,
                output          = output,
                passed          = fit_res.passed,
            )
            evo_log.history.append(rec)

            event_dict = {
                "agent_id": agent.id,
                "iteration": iteration,
                "original_prompt_snippet": current_prompt[:120],
                "mutated_prompt_snippet": mutated_prompt[:120],
                "fitness_before": score_before,
                "fitness_after": fit_res.score,
                "timestamp": rec.timestamp,
            }
            self._all_logs.append(event_dict)

            # Enqueue to Eel bridge for real-time streaming
            try:
                from aether_forge.bridge import enqueue_mutation_event
                enqueue_mutation_event(event_dict)
            except Exception:
                pass

            # Persist to SQLite
            try:
                store = await SQLiteStore.get()
                await store.save_evolution_log({
                    "id": str(uuid.uuid4()),
                    "agent_id": agent.id,
                    "task_id": task.id,
                    "iteration": iteration,
                    "original_prompt": current_prompt,
                    "mutated_prompt": mutated_prompt,
                    "fitness_before": score_before,
                    "fitness_after": fit_res.score,
                    "created_at": rec.timestamp,
                })
            except Exception as exc:
                log.warning("Could not persist evolution record: %s", exc)

            current_prompt = mutated_prompt
            score_before = fit_res.score
            last_failure = fit_res.failure_reason or f"Fitness score {fit_res.score:.2f} < {FITNESS_PASS_THRESHOLD}"

            if fit_res.passed:
                agent.status = AgentStatus.PASSED.value
                evo_log.success = True
                evo_log.final_score = fit_res.score
                evo_log.iterations = iteration
                log.info("Agent %s successfully evolved and passed at iteration %d (score=%.3f)", agent.name, iteration, fit_res.score)
                return evo_log

        # If exhausted all iterations without passing
        agent.status = AgentStatus.FAILED.value
        evo_log.success = False
        evo_log.final_score = fit_res.score
        evo_log.iterations = max_iterations
        log.warning("Agent %s failed to pass after %d evolution iterations (final score=%.3f)", agent.name, max_iterations, fit_res.score)
        return evo_log
