# =============================================================================
# SS4 Studios — Aether-Forge Meta-Engine
# aether_forge/swarm/orchestrator.py — Master Swarm Orchestrator (Module 1)
# =============================================================================
# MasterOrchestrator is the central coordinator for recursive agent swarms.
# It breaks high-level user directives into discrete subtasks, spawns clone
# agents to tackle each task in parallel, and runs automated fitness evaluation
# and mutation loops until all tasks meet quality criteria.
#
# Core API:
#   decompose_goal(goal: str) -> list[SubTask]
#   spawn_clone(task: SubTask) -> CloneAgent
#   run_swarm(goal: str) -> dict
# =============================================================================

from __future__ import annotations

import asyncio
import json
import logging
import re
import time
import uuid
from typing import Any

from aether_forge.config import (
    MAX_CONCURRENT_CLONES,
    MAX_EVOLUTION_ITERATIONS,
    FITNESS_PASS_THRESHOLD,
    DEFAULT_LLM_MODEL,
)
from aether_forge.swarm.agent import CloneAgent, AgentStatus, SubTask
from aether_forge.swarm.registry import CloneRegistry
from aether_forge.swarm.fitness import FitnessEvaluator, FitnessResult
from aether_forge.swarm.mutation import MutationEngine, EvolutionLog
from aether_forge.utils.llm import llm_chat
from aether_forge.utils.logger import get_logger
from aether_forge.utils.storage import SQLiteStore

log: logging.Logger = get_logger(__name__)


class MasterOrchestrator:
    """
    Master Swarm Orchestrator.

    Coordinates goal decomposition, clone agent lifecycle, parallel async
    dispatch, fitness assessment, prompt mutation, and aggregation of results.
    """

    _instance: "MasterOrchestrator | None" = None

    @classmethod
    def get_instance(cls) -> "MasterOrchestrator":
        """Singleton accessor."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(
        self,
        registry: CloneRegistry | None = None,
        evaluator: FitnessEvaluator | None = None,
        mutator: MutationEngine | None = None,
    ) -> None:
        self.registry: CloneRegistry   = registry or CloneRegistry.instance()
        self.evaluator: FitnessEvaluator = evaluator or FitnessEvaluator()
        self.mutator: MutationEngine   = mutator or MutationEngine(evaluator=self.evaluator)
        self._clone_counter: int       = 0

    # ---------------------------------------------------------------------------
    # Step 1: Goal Decomposition
    # ---------------------------------------------------------------------------

    async def decompose_goal(self, goal: str) -> list[SubTask]:
        """
        Decompose a high-level goal into actionable sub-tasks using the LLM.

        Parameters
        ----------
        goal : The user's input objective or mission prompt.

        Returns
        -------
        list[SubTask] — Ordered list of discrete subtasks.
        """
        log.info("Decomposing goal: %s", goal)
        goal_id = str(uuid.uuid4())

        decomposition_system = (
            "You are the Swarm Decomposition Core for the Aether-Forge Meta-Engine. "
            "Your job is to break a high-level creative or technical objective into 3 to 6 logical, "
            "executable subtasks for autonomous AI clone agents. "
            "Each subtask must be distinct, self-contained, and clearly specified. "
            "Respond ONLY with a valid JSON array of strings, where each string describes one subtask. "
            "Do not include markdown fences, comments, or extra conversational text."
        )

        decomposition_user = (
            f"GOAL:\n{goal}\n\n"
            "Decompose this into 3-6 distinct subtasks in a JSON array of strings."
        )

        subtask_descriptions: list[str] = []

        try:
            raw = await llm_chat(
                messages=[
                    {"role": "system", "content": decomposition_system},
                    {"role": "user",   "content": decomposition_user},
                ],
                temperature=0.4,
                max_tokens=768,
            )

            # Extract JSON array
            json_match = re.search(r"\[[\s\S]+?\]", raw)
            if json_match:
                parsed = json.loads(json_match.group())
                if isinstance(parsed, list) and all(isinstance(x, str) for x in parsed):
                    subtask_descriptions = parsed
        except Exception as exc:
            log.warning("LLM goal decomposition failed: %s; falling back to heuristic breakdown", exc)

        # Fallback heuristic breakdown if LLM failed or returned empty list
        if not subtask_descriptions:
            subtask_descriptions = [
                f"Analyze domain context and architectural requirements for: {goal}",
                f"Synthesize core technical specification and implementation components for: {goal}",
                f"Validate edge cases, integration fidelity, and documentation for: {goal}",
            ]

        tasks: list[SubTask] = []
        store = await SQLiteStore.get()
        for idx, desc in enumerate(subtask_descriptions):
            task = SubTask(
                id=str(uuid.uuid4()),
                goal_id=goal_id,
                description=desc.strip(),
                index=idx,
                status="pending",
                created_at=time.time(),
            )
            tasks.append(task)
            try:
                await store.upsert_task(task.to_dict())
            except Exception as exc:
                log.warning("Could not persist task %s: %s", task.id[:8], exc)

        log.info("Goal decomposed into %d subtasks (goal_id=%s)", len(tasks), goal_id[:8])
        return tasks

    # ---------------------------------------------------------------------------
    # Step 2: Clone Spawning & Registration
    # ---------------------------------------------------------------------------

    def spawn_clone(self, task: SubTask) -> CloneAgent:
        """
        Instantiate and initialize a CloneAgent configured for *task*.

        Parameters
        ----------
        task : The SubTask assigned to this clone.

        Returns
        -------
        CloneAgent — Unregistered initialized clone instance.
        """
        self._clone_counter += 1
        agent_name = f"AetherClone-{self._clone_counter:03d}"

        agent_prompt = (
            f"You are {agent_name}, an elite autonomous clone agent in the Aether-Forge Meta-Engine swarm. "
            f"Your specific mission is:\n{task.description}\n\n"
            "Provide thorough, high-precision, production-grade work. "
            "Ensure full logical coherence, precise syntax, and complete adherence to specifications."
        )

        agent = CloneAgent(
            id=str(uuid.uuid4()),
            name=agent_name,
            system_prompt=agent_prompt,
            task=task,
            status=AgentStatus.IDLE.value,
            model=DEFAULT_LLM_MODEL,
        )

        log.info("Spawned clone agent %s for task %s", agent.name, task.id[:8])
        return agent

    # ---------------------------------------------------------------------------
    # Step 3: Swarm Execution Loop
    # ---------------------------------------------------------------------------

    async def _execute_task_pipeline(
        self,
        task: SubTask,
        semaphore: asyncio.Semaphore,
    ) -> dict[str, Any]:
        """
        Execute the complete lifecycle for a single task:
        Spawn clone -> Register -> Run initial execution -> Evaluate -> Mutate/Evolve until pass or limit.
        Guarded by a concurrency semaphore.
        """
        async with semaphore:
            clone = self.spawn_clone(task)
            await self.registry.register(clone)

            log.info("Running task pipeline for %s (%s)", clone.name, task.description[:40])

            # Initial run
            try:
                clone.status = AgentStatus.RUNNING.value
                await self.registry.update(clone)

                output = await clone.run(task.description)
                clone.status = AgentStatus.EVALUATING.value
                await self.registry.update(clone)

                # Fitness assessment
                fit_res: FitnessResult = await self.evaluator.evaluate(task, output, agent_id=clone.id)
                clone.fitness_score = fit_res.score

                if fit_res.passed:
                    clone.status = AgentStatus.PASSED.value
                    task.status = "passed"
                    await self.registry.update(clone)
                    return {
                        "task": task.to_dict(),
                        "agent": clone.to_dict(),
                        "passed": True,
                        "fitness_score": fit_res.score,
                        "iterations": 1,
                        "output": output,
                        "evolution_log": None,
                    }

                # If fitness below threshold, enter evolution loop
                log.info(
                    "Clone %s score %.3f < threshold %.2f; initiating mutation loop",
                    clone.name, fit_res.score, FITNESS_PASS_THRESHOLD
                )
                clone.status = AgentStatus.MUTATING.value
                await self.registry.update(clone)

                evo_log: EvolutionLog = await self.mutator.evolve(
                    task=task,
                    agent=clone,
                    max_iterations=MAX_EVOLUTION_ITERATIONS,
                )

                task.status = "passed" if evo_log.success else "failed"
                await self.registry.update(clone)

                return {
                    "task": task.to_dict(),
                    "agent": clone.to_dict(),
                    "passed": evo_log.success,
                    "fitness_score": evo_log.final_score,
                    "iterations": evo_log.iterations,
                    "output": clone.output,
                    "evolution_log": evo_log.to_dict(),
                }

            except Exception as exc:
                log.exception("Task pipeline failed for %s: %s", clone.name, exc)
                clone.status = AgentStatus.ERROR.value
                task.status = "error"
                await self.registry.update(clone)
                return {
                    "task": task.to_dict(),
                    "agent": clone.to_dict(),
                    "passed": False,
                    "fitness_score": 0.0,
                    "iterations": clone.iteration_count,
                    "output": None,
                    "error": str(exc),
                }

    async def run_swarm(self, goal: str) -> dict[str, Any]:
        """
        Execute full autonomous swarm workflow for *goal*:
        1. Decompose goal into sub-tasks via LLM.
        2. Spawn clone agents for all sub-tasks.
        3. Concurrently execute, evaluate, and evolve agents up to MAX_CONCURRENT_CLONES.
        4. Synthesize final results report.

        Parameters
        ----------
        goal : High-level directive from user.

        Returns
        -------
        dict — Detailed swarm execution summary.
        """
        start_time = time.time()
        log.info("=== LAUNCHING SWARM FOR GOAL: %s ===", goal)

        tasks = await self.decompose_goal(goal)
        semaphore = asyncio.Semaphore(MAX_CONCURRENT_CLONES)

        # Dispatch all task pipelines concurrently with semaphore bound
        coroutines = [self._execute_task_pipeline(task, semaphore) for task in tasks]
        results = await asyncio.gather(*coroutines, return_exceptions=False)

        duration = time.time() - start_time
        passed_count = sum(1 for r in results if r.get("passed"))
        total_count = len(results)
        avg_fitness = (
            sum(r.get("fitness_score", 0.0) for r in results) / total_count
            if total_count > 0 else 0.0
        )

        summary = {
            "goal": goal,
            "duration_seconds": round(duration, 2),
            "total_tasks": total_count,
            "passed_tasks": passed_count,
            "failed_tasks": total_count - passed_count,
            "average_fitness": round(avg_fitness, 4),
            "success": passed_count == total_count,
            "tasks_summary": results,
        }

        log.info(
            "=== SWARM RUN COMPLETE: %d/%d tasks passed (avg_score=%.3f, elapsed=%.2fs) ===",
            passed_count, total_count, avg_fitness, duration
        )

        return summary
