import asyncio
import os
import unittest
from unittest.mock import patch

import groq
import httpx
from fastapi.testclient import TestClient

from core.llm import get_structured_llm
from main import app
from models import ActionItem, StructuredAnalysis


def _sample_analysis() -> StructuredAnalysis:
    return StructuredAnalysis(
        title="Safari Checkout Freeze",
        category="bug_report",
        sentiment="negative",
        summary="Checkout Pay button freezes on Safari 18 after v2.4.",
        key_points=["Affects Safari 18 users", "Started after v2.4 release"],
        action_items=[
            ActionItem(task="Check webhook logs", owner="Priya", priority="high")
        ],
    )


class FakeStructuredLLM:
    def __init__(self, handler):
        self._handler = handler

    async def ainvoke(self, messages):
        return await self._handler(messages)


class AppTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_ui_and_static_assets(self) -> None:
        home = self.client.get("/")
        self.assertEqual(home.status_code, 200)
        self.assertIn("Structured JSON Text Analyzer", home.text)

        css = self.client.get("/frontend/style.css")
        self.assertEqual(css.status_code, 200)

        js = self.client.get("/frontend/app.js")
        self.assertEqual(js.status_code, 200)

    def test_health(self) -> None:
        res = self.client.get("/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "ok")

    def test_core_get_structured_llm_requires_api_key(self) -> None:
        with patch.dict(os.environ, {"GROQ_API_KEY": ""}):
            with self.assertRaises(RuntimeError):
                get_structured_llm()

    def test_analyze_returns_structured_json(self) -> None:
        expected = _sample_analysis()

        async def fake_ainvoke(_messages):
            return expected

        with patch(
            "main.get_structured_llm",
            return_value=FakeStructuredLLM(fake_ainvoke),
        ):
            res = self.client.post("/analyze", json={"text": "Safari 18 checkout freezes."})

        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["status"], "ok")
        self.assertEqual(body["data"], expected.model_dump())

    def test_api_timeout_fails_politely(self) -> None:
        async def timeout_ainvoke(_messages):
            req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
            raise groq.APITimeoutError(request=req)

        with patch(
            "main.get_structured_llm",
            return_value=FakeStructuredLLM(timeout_ainvoke),
        ):
            res = self.client.post("/analyze", json={"text": "Hello", "timeout_seconds": 2.0})

        self.assertEqual(res.status_code, 504)
        body = res.json()
        self.assertEqual(body["status"], "error")
        self.assertEqual(body["error"], "llm_timeout")
        self.assertTrue(body["retryable"])
        self.assertIn("timed out", body["message"].lower())

    def test_slow_call_hits_timeout_and_fails_politely(self) -> None:
        async def slow_ainvoke(_messages):
            await asyncio.sleep(0.3)

        with patch(
            "main.get_structured_llm",
            return_value=FakeStructuredLLM(slow_ainvoke),
        ):
            res = self.client.post("/analyze", json={"text": "Hello", "timeout_seconds": 0.02})

        self.assertEqual(res.status_code, 504)
        self.assertEqual(res.json()["error"], "llm_timeout")

    def test_missing_api_key_fails_politely(self) -> None:
        with patch.dict(os.environ, {"GROQ_API_KEY": ""}):
            res = self.client.post("/analyze", json={"text": "Hello"})

        self.assertEqual(res.status_code, 503)
        self.assertEqual(res.json()["error"], "missing_api_key")


if __name__ == "__main__":
    unittest.main()
