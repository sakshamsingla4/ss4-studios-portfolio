import asyncio
import sys
import unittest

from aether_forge.swarm.orchestrator import MasterOrchestrator
from aether_forge.swarm.fitness import FitnessEvaluator
from aether_forge.swarm.mutation import MutationEngine
from aether_forge.lore.forge import LoreForge
from aether_forge.telemetry.monitor import TelemetryMonitor
from aether_forge.utils.storage import SQLiteStore

class TestAetherForge(unittest.IsolatedAsyncioTestCase):

    async def test_module1_orchestrator(self):
        orch = MasterOrchestrator()
        result = await orch.run_swarm("Autonomous System Diagnostics")
        self.assertTrue(result["success"])
        self.assertGreaterEqual(result["passed_tasks"], 1)
        self.assertGreater(result["average_fitness"], 0.7)

    async def test_module2_fitness(self):
        evaluator = FitnessEvaluator()
        store = await SQLiteStore.get()
        task = {
            "id": "test-task-1",
            "goal_id": "test-goal",
            "description": "Implement authentication validation function in Python",
            "index": 0,
            "status": "pending",
            "created_at": 0.0
        }
        await store.upsert_task(task)
        from aether_forge.swarm.agent import SubTask
        subtask = SubTask(id="test-task-1", goal_id="test-goal", description="Implement auth function")
        
        valid_code = "```python\ndef validate_auth(token):\n    return token is not None\n```\nLogic and syntax check passed."
        res = await evaluator.evaluate(subtask, valid_code)
        self.assertTrue(res.syntax_ok)
        self.assertTrue(res.passed)

    async def test_module3_mutation(self):
        engine = MutationEngine()
        mutated = await engine.mutate_prompt(
            "Generate system code",
            "Missing required return typing",
            iteration=1
        )
        self.assertIsInstance(mutated, str)
        self.assertGreater(len(mutated), 10)

    async def test_module4_lore_forge(self):
        forge = LoreForge.instance()
        entry_id = forge.ingest("web_novel_lore", "The Boy ascended the high astral nexus.")
        self.assertTrue(entry_id)
        results = forge.query("astral nexus")
        self.assertGreaterEqual(len(results), 1)

    async def test_module5_telemetry(self):
        monitor = TelemetryMonitor()
        snapshot = monitor.snapshot()
        self.assertIn("cpu_percent", snapshot)
        self.assertIn("memory_percent", snapshot)
        self.assertIn("memory_used_mb", snapshot)

if __name__ == "__main__":
    unittest.main()
