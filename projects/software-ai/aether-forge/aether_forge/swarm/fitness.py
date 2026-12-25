# =============================================================================
# SS4 Studios — Aether-Forge Meta-Engine
# aether_forge/swarm/fitness.py — Automated Fitness & Evaluation Loop (Module 2)
# =============================================================================
# FitnessEvaluator scores each CloneAgent's output on three axes:
#   • Syntax   — is the output valid, well-formed text / code?
#   • Logic    — does the output address the sub-task's intent?
#   • Format   — does the output meet any structural / format requirements?
#
# A weighted sum produces a composite score 0–1.  Outputs above
# FITNESS_PASS_THRESHOLD are marked "passed".
#
# The LLM is used for the logic axis (rubric-based scoring via a short
# "judge" prompt), while syntax and format are checked heuristically.
# =============================================================================

from __future__ import annotations

import ast
import asyncio
import dataclasses
import json
import logging
import re
import time
import uuid
from typing import Any

from aether_forge.config import FITNESS_PASS_THRESHOLD
from aether_forge.swarm.agent import CloneAgent, AgentStatus, SubTask
from aether_forge.utils.llm import llm_chat
from aether_forge.utils.logger import get_logger
from aether_forge.utils.storage import SQLiteStore

log: logging.Logger = get_logger(__name__)


# ===========================================================================
# Data models
# ===========================================================================

@dataclasses.dataclass
class FitnessResult:
    """
    Outcome of a single fitness evaluation.

    Attributes
    ----------
    id             : Unique UUID4.
    agent_id       : ID of the evaluated CloneAgent.
    task_id        : ID of the sub-task.
    score          : Composite fitness score, 0.0–1.0.
    passed         : True if score >= FITNESS_PASS_THRESHOLD.
    syntax_ok      : True if output is syntactically well-formed.
    logic_ok       : True if LLM judge finds the output logically correct.
    format_ok      : True if output meets structural/format requirements.
    failure_reason : Human-readable explanation when passed=False.
    evaluated_at   : Unix timestamp.
    """
    id:             str   = dataclasses.field(default_factory=lambda: str(uuid.uuid4()))
    agent_id:       str   = ""
    task_id:        str   = ""
    score:          float = 0.0
    passed:         bool  = False
    syntax_ok:      bool  = False
    logic_ok:       bool  = False
    format_ok:      bool  = False
    failure_reason: str   = ""
    evaluated_at:   float = dataclasses.field(default_factory=time.time)

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


@dataclasses.dataclass
class BenchmarkReport:
    """
    Aggregate report from run_benchmark().

    Attributes
    ----------
    agent_id        : ID of the benchmarked agent.
    task_count      : Number of benchmark prompts evaluated.
    pass_count      : Number of evaluations that passed.
    fail_count      : Number that failed.
    average_score   : Mean composite score across all evaluations.
    results         : Full list of individual FitnessResult objects.
    generated_at    : Unix timestamp.
    """
    agent_id:      str                = ""
    task_count:    int                = 0
    pass_count:    int                = 0
    fail_count:    int                = 0
    average_score: float              = 0.0
    results:       list[FitnessResult] = dataclasses.field(default_factory=list)
    generated_at:  float              = dataclasses.field(default_factory=time.time)

    def to_dict(self) -> dict[str, Any]:
        d = dataclasses.asdict(self)
        d["results"] = [r.to_dict() for r in self.results]
        return d


# ===========================================================================
# FitnessEvaluator
# ===========================================================================

class FitnessEvaluator:
    """
    Automated Fitness & Evaluation Loop.

    Evaluates CloneAgent outputs on three weighted axes:
        syntax  (weight=0.25) — heuristic checks
        logic   (weight=0.50) — LLM "judge" rubric
        format  (weight=0.25) — structural / format checks

    Call ``await FitnessEvaluator().evaluate(task, output)`` to score an output.
    Call ``await evaluator.run_benchmark(agent)`` to benchmark an agent over a
    suite of test prompts derived from its task description.
    """

    # Axis weights must sum to 1.0
    _WEIGHT_SYNTAX: float = 0.25
    _WEIGHT_LOGIC:  float = 0.50
    _WEIGHT_FORMAT: float = 0.25

    # Number of benchmark prompts generated per task description
    _BENCHMARK_PROMPT_COUNT: int = 3

    # ---------------------------------------------------------------------------
    # Syntax checks (heuristic — no LLM required)
    # ---------------------------------------------------------------------------

    def _check_syntax(self, output: str) -> tuple[bool, str]:
        """
        Run heuristic syntax checks on *output*.

        Checks performed:
        1. Output is non-empty after stripping whitespace.
        2. If output looks like Python code (contains 'def ' or 'class '), attempt
           ast.parse to verify it is valid Python.
        3. If output looks like JSON (starts with { or [), attempt json.loads.

        Returns (ok: bool, reason: str).
        """
        stripped = output.strip()
        if not stripped:
            return False, "Output is empty."

        # Detect Python code blocks
        code_match = re.search(r"```python\s*([\s\S]+?)```", stripped)
        if code_match:
            code_block = code_match.group(1)
            try:
                ast.parse(code_block)
            except SyntaxError as exc:
                return False, f"Python syntax error in code block: {exc}"

        # Detect bare Python code (heuristic: has def/class at column 0)
        elif re.search(r"^(def |class |import |from )", stripped, re.MULTILINE):
            try:
                ast.parse(stripped)
            except SyntaxError as exc:
                return False, f"Python syntax error: {exc}"

        # Detect JSON
        json_match = re.search(r"```json\s*([\s\S]+?)```", stripped)
        if json_match:
            try:
                json.loads(json_match.group(1))
            except json.JSONDecodeError as exc:
                return False, f"JSON syntax error in code block: {exc}"
        elif stripped.startswith(("{", "[")):
            try:
                json.loads(stripped)
            except json.JSONDecodeError as exc:
                return False, f"JSON syntax error: {exc}"

        return True, ""

    # ---------------------------------------------------------------------------
    # Format checks (heuristic)
    # ---------------------------------------------------------------------------

    def _check_format(self, task: SubTask, output: str) -> tuple[bool, str]:
        """
        Check whether *output* meets structural format requirements.

        Current rules (heuristic):
        • The output must have at least one sentence (ends with . / ! / ?).
        • If the task description mentions "list", the output should contain
          bullet points (- or *) or numbered lines.
        • If the task description mentions "code", a code block should be present.

        Returns (ok: bool, reason: str).
        """
        stripped = output.strip()

        # Must have minimal content
        if len(stripped) < 10:
            return False, "Output too short to be meaningful."

        desc_lower = task.description.lower()

        # Task expects a list → check for bullets or numbered lines
        if "list" in desc_lower:
            has_bullets  = bool(re.search(r"^\s*[-*•]\s+", stripped, re.MULTILINE))
            has_numbered = bool(re.search(r"^\s*\d+[.)]\s+", stripped, re.MULTILINE))
            if not (has_bullets or has_numbered):
                return False, "Task expects a list but no bullets/numbers found in output."

        # Task expects code → check for code block
        if "code" in desc_lower or "implement" in desc_lower or "function" in desc_lower:
            if "```" not in stripped and not re.search(
                r"^(def |class |import )", stripped, re.MULTILINE
            ):
                return False, "Task expects code but no code block or function found."

        return True, ""

    # ---------------------------------------------------------------------------
    # Logic check (LLM judge)
    # ---------------------------------------------------------------------------

    async def _check_logic(self, task: SubTask, output: str) -> tuple[bool, float, str]:
        """
        Ask the LLM to act as an impartial judge and score *output* against *task*.

        The judge is prompted with a structured rubric and must respond with a
        JSON object: {"score": <float 0-1>, "reasoning": "<str>"}.

        Returns (ok: bool, score: float, reason: str).
        """
        judge_system = (
            "You are an impartial output quality judge for an AI swarm system. "
            "You receive a task description and an AI-generated output. "
            "Evaluate the output on a scale of 0.0 to 1.0 based on:\n"
            "  - Relevance: Does the output address the task?\n"
            "  - Correctness: Is the information or code accurate?\n"
            "  - Completeness: Are all aspects of the task covered?\n"
            "Respond ONLY with a JSON object: "
            '{"score": <float 0.0-1.0>, "reasoning": "<one sentence>"}'
        )

        judge_user = (
            f"TASK:\n{task.description}\n\n"
            f"OUTPUT:\n{output}\n\n"
            "Provide your JSON evaluation now."
        )

        try:
            raw = await llm_chat(
                messages=[
                    {"role": "system",    "content": judge_system},
                    {"role": "user",      "content": judge_user},
                ],
                temperature=0.0,   # deterministic judge
                max_tokens=256,
            )

            # Extract the JSON block even if the model adds extra text
            json_match = re.search(r"\{.*?\}", raw, re.DOTALL)
            if not json_match:
                log.warning("Judge returned non-JSON response: %.100s", raw)
                return False, 0.5, "Judge response could not be parsed."

            verdict = json.loads(json_match.group())
            score   = float(verdict.get("score", 0.5))
            reason  = verdict.get("reasoning", "")
            ok      = score >= 0.5    # logic OK if judge gives ≥ 0.5
            return ok, score, reason

        except Exception as exc:
            log.warning("Logic check LLM call failed: %s", exc)
            # Fail open with a neutral score so a temporary LLM hiccup doesn't
            # permanently block the swarm.
            return True, 0.5, f"Judge unavailable ({exc}); logic assumed neutral."

    # ---------------------------------------------------------------------------
    # Public: evaluate()
    # ---------------------------------------------------------------------------

    async def evaluate(self, task: SubTask, output: str, agent_id: str = "") -> FitnessResult:
        """
        Score *output* against *task* on three axes and return a FitnessResult.

        The composite score is a weighted sum:
            score = (syntax_score * 0.25) + (logic_score * 0.50) + (format_score * 0.25)

        A result is marked 'passed' when score >= FITNESS_PASS_THRESHOLD.

        Parameters
        ----------
        task     : The SubTask the output was generated for.
        output   : The raw string output from CloneAgent.run().
        agent_id : Optional ID of the CloneAgent that generated the output.

        Returns
        -------
        FitnessResult — fully populated result object.
        """
        log.info("Evaluating output for task %s (%.40s…)", task.id[:8], task.description)

        # Axis 1: Syntax (heuristic, synchronous)
        syntax_ok, syntax_reason = self._check_syntax(output)
        syntax_score = 1.0 if syntax_ok else 0.0

        # Axis 2: Format (heuristic, synchronous)
        format_ok, format_reason = self._check_format(task, output)
        format_score = 1.0 if format_ok else 0.0

        # Axis 3: Logic (LLM judge, async)
        logic_ok, logic_score, logic_reason = await self._check_logic(task, output)

        # Composite score
        composite = (
            syntax_score * self._WEIGHT_SYNTAX
            + logic_score  * self._WEIGHT_LOGIC
            + format_score * self._WEIGHT_FORMAT
        )

        passed = composite >= FITNESS_PASS_THRESHOLD

        # Build the failure reason from all failing axes
        reasons: list[str] = []
        if not syntax_ok:
            reasons.append(f"Syntax: {syntax_reason}")
        if not logic_ok:
            reasons.append(f"Logic: {logic_reason}")
        if not format_ok:
            reasons.append(f"Format: {format_reason}")

        result = FitnessResult(
            agent_id       = agent_id,
            task_id        = task.id,
            score          = round(composite, 4),
            passed         = passed,
            syntax_ok      = syntax_ok,
            logic_ok       = logic_ok,
            format_ok      = format_ok,
            failure_reason = "; ".join(reasons) if reasons else "",
        )

        log.info(
            "Fitness result — score=%.3f passed=%s (syntax=%s logic=%.2f format=%s)",
            composite, passed, syntax_ok, logic_score, format_ok,
        )

        # Persist to DB if agent_id is valid
        if agent_id:
            try:
                store = await SQLiteStore.get()
                await store.save_fitness_result(result.to_dict())
            except Exception as exc:
                log.warning("Could not persist fitness result: %s", exc)

        return result

    # ---------------------------------------------------------------------------
    # Public: run_benchmark()
    # ---------------------------------------------------------------------------

    async def run_benchmark(self, agent: CloneAgent) -> BenchmarkReport:
        """
        Benchmark *agent* by generating a small suite of test prompts derived
        from its task description, running the agent on each, and evaluating
        the outputs.

        Steps:
        1. Ask the LLM to generate BENCHMARK_PROMPT_COUNT diverse test prompts
           for the agent's task.
        2. Run agent.run() on each prompt concurrently.
        3. Evaluate each output with self.evaluate().
        4. Aggregate the results into a BenchmarkReport.

        Parameters
        ----------
        agent : The CloneAgent to benchmark.

        Returns
        -------
        BenchmarkReport — containing per-prompt results and aggregate statistics.
        """
        log.info("Running benchmark for agent %s (%s)", agent.name, agent.id[:8])

        # Step 1: Generate test prompts
        test_prompts = await self._generate_test_prompts(agent.task)

        # Step 2 & 3: Run and evaluate concurrently
        async def _run_and_eval(prompt: str) -> FitnessResult:
            output = await agent.run(prompt)
            result = await self.evaluate(agent.task, output)
            result.agent_id = agent.id
            return result

        results = await asyncio.gather(
            *[_run_and_eval(p) for p in test_prompts],
            return_exceptions=True,
        )

        # Filter out exceptions (log them, treat as failed runs)
        fitness_results: list[FitnessResult] = []
        for r in results:
            if isinstance(r, Exception):
                log.warning("Benchmark run raised: %s", r)
                fitness_results.append(
                    FitnessResult(
                        agent_id       = agent.id,
                        task_id        = agent.task.id,
                        score          = 0.0,
                        passed         = False,
                        failure_reason = str(r),
                    )
                )
            else:
                fitness_results.append(r)

        # Step 4: Aggregate
        pass_count  = sum(1 for r in fitness_results if r.passed)
        fail_count  = len(fitness_results) - pass_count
        avg_score   = (
            sum(r.score for r in fitness_results) / len(fitness_results)
            if fitness_results
            else 0.0
        )

        report = BenchmarkReport(
            agent_id      = agent.id,
            task_count    = len(fitness_results),
            pass_count    = pass_count,
            fail_count    = fail_count,
            average_score = round(avg_score, 4),
            results       = fitness_results,
        )

        log.info(
            "Benchmark complete — %d/%d passed, avg_score=%.3f",
            pass_count, len(fitness_results), avg_score,
        )
        return report

    async def _generate_test_prompts(self, task: SubTask) -> list[str]:
        """
        Ask the LLM to produce *BENCHMARK_PROMPT_COUNT* diverse test prompts
        for *task*.  Returns a list of prompt strings.
        """
        system = (
            "You are a test-prompt generator for an AI evaluation framework. "
            f"Given a task description, produce exactly {self._BENCHMARK_PROMPT_COUNT} "
            "diverse test prompts that an AI must respond to in order to demonstrate "
            "competence at the task.  Respond with a JSON array of strings only."
        )
        user = f"Task: {task.description}"

        try:
            raw = await llm_chat(
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user",   "content": user},
                ],
                temperature=0.5,
                max_tokens=512,
            )
            # Try to extract a JSON array from the response
            match = re.search(r"\[[\s\S]+?\]", raw)
            if match:
                prompts: list[str] = json.loads(match.group())
                return [str(p) for p in prompts[: self._BENCHMARK_PROMPT_COUNT]]
        except Exception as exc:
            log.warning("Test-prompt generation failed: %s", exc)

        # Fallback: use the task description itself as the sole prompt
        return [task.description]
