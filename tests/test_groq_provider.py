"""Offline tests for the Groq model chain; no network or API key required."""
import asyncio
import os
import pathlib
import sys
import types
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
_pkg = types.ModuleType("pymonica")
_pkg.__path__ = [str(ROOT / "pymonica")]
sys.modules.setdefault("pymonica", _pkg)

from pymonica.monica.config import load_config  # noqa: E402
from pymonica.monica.providers import AllModelsFailed, GroqProviderManager  # noqa: E402

MODELS = [
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
    "allam-2-7b",
]


def make_config(**overrides):
    values = dict(
        api_key="test-key", models=MODELS, max_concurrency=2,
        timeout=2, max_output_tokens=64, temperature=0.5,
    )
    values.update(overrides)
    return types.SimpleNamespace(**values)


class GroqFallbackTests(unittest.IsolatedAsyncioTestCase):
    def manager(self, failing=(), responses=None):
        manager = GroqProviderManager(make_config())
        manager._client = object()
        manager.calls = []
        responses = responses or {}

        async def fake_call(client, model, system, turns):
            manager.calls.append(model)
            if model in failing:
                raise RuntimeError("temporary failure")
            return responses.get(model, "reply")

        manager._call = fake_call
        return manager

    async def test_exact_model_order(self):
        self.assertEqual(load_config().models, MODELS)

    async def test_primary_success_stops_chain(self):
        manager = self.manager()
        result = await manager.generate("system", [("user", "hi")])
        self.assertEqual(result[1], MODELS[0])
        self.assertEqual(manager.calls, [MODELS[0]])

    async def test_primary_failure_uses_second(self):
        manager = self.manager(failing=[MODELS[0]])
        result = await manager.generate("system", [("user", "hi")])
        self.assertEqual(result[1], MODELS[1])
        self.assertEqual(manager.calls, MODELS[:2])

    async def test_failures_follow_all_models_in_order(self):
        manager = self.manager(failing=MODELS[:3])
        result = await manager.generate("system", [("user", "hi")])
        self.assertEqual(result[1], MODELS[3])
        self.assertEqual(manager.calls, MODELS)

    async def test_all_failures_raise_friendly_boundary_exception(self):
        manager = self.manager(failing=MODELS)
        with self.assertRaises(AllModelsFailed):
            await manager.generate("system", [("user", "hi")])
        self.assertEqual(manager.calls, MODELS)

    async def test_daily_429_cools_model_and_does_not_retry_it(self):
        manager = self.manager()
        class RateLimit(Exception):
            status_code = 429
        async def fail_primary(client, model, system, turns):
            manager.calls.append(model)
            if model == MODELS[0]:
                raise RateLimit("daily quota exceeded")
            return "fallback reply"
        manager._call = fail_primary
        await manager.generate("system", [("user", "hi")])
        manager.calls.clear()
        await manager.generate("system", [("user", "again")])
        self.assertNotIn(MODELS[0], manager.calls)

    async def test_auth_failure_does_not_try_fallback_models(self):
        manager = self.manager()
        class Unauthorized(Exception):
            status_code = 401
        async def fail_auth(client, model, system, turns):
            manager.calls.append(model)
            raise Unauthorized("invalid key")
        manager._call = fail_auth
        with self.assertRaises(AllModelsFailed):
            await manager.generate("system", [("user", "hi")])
        self.assertEqual(manager.calls, [MODELS[0]])
        self.assertTrue(manager._auth_failed)

    async def test_missing_key_fails_without_client_creation(self):
        manager = GroqProviderManager(make_config(api_key=""))
        with self.assertRaises(AllModelsFailed):
            await manager.generate("system", [("user", "hi")])
        self.assertIsNone(manager._client)


if __name__ == "__main__":
    unittest.main()
