"""Exercise the HTTP boundaries without contacting any external service."""

import json
import unittest
from contextlib import contextmanager
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from backend import config
from backend import providers as p
from backend.main import app
from backend.resume import parse_cv


def reply(content="Working", code=200, headers=None):
    return httpx.Response(
        code,
        json={"choices": [{"message": {"content": content}}]},
        headers=headers,
        request=httpx.Request("POST", "https://example.invalid"),
    )


def stream(*lines, code=200):
    @contextmanager
    def respond():
        yield httpx.Response(
            code,
            text="\n".join("data: " + line for line in lines),
            request=httpx.Request("POST", "https://example.invalid"),
        )

    return respond()


def delta(text):
    return json.dumps({"choices": [{"delta": {"content": text}}]})


class Failover(unittest.TestCase):
    def setUp(self):
        self.enterContext(
            patch.multiple(
                config,
                GROQ="key1",
                GEMINI="key2",
                OPENROUTER="key3",
                ORDER="groq,gemini,openrouter",
                OPENROUTER_MODEL="openrouter/free",
                PINE="",
                REDIS="",
                TOKEN="",
            )
        )
        self.enterContext(patch.object(p, "_until", {}))
        self.client = TestClient(app, client=("failover-test", 55))

    def test_rate_limit_and_recovery(self):
        with (
            patch.object(p.time, "monotonic", return_value=200) as now,
            patch.object(
                httpx,
                "post",
                side_effect=[
                    reply(code=429, headers={"Retry-After": "90"}),
                    reply(),
                    reply(),
                    reply(),
                ],
            ) as send,
        ):
            self.assertEqual(p.generate("test", {}), "Working")
            self.assertEqual(p.status()[0]["state"], "Cooling down")
            now.return_value = 289
            p.generate("test", {})
            now.return_value = 291
            p.generate("test", {})
            self.assertEqual(
                [x.args[0] for x in send.call_args_list],
                [p.URLS[n] for n in ("groq", "gemini", "gemini", "groq")],
            )
            self.assertEqual(
                send.call_args_list[1].kwargs["headers"]["Authorization"], "Bearer key2"
            )

    def test_openrouter_free_only(self):
        with patch.object(
            httpx,
            "post",
            side_effect=[httpx.ReadTimeout("timeout"), reply(code=503), reply()],
        ) as send:
            p.generate("test", {})
            body = send.call_args.kwargs["json"]
            self.assertEqual(body["model"], "openrouter/free")
            self.assertEqual(
                body["provider"]["max_price"], {"prompt": 0, "completion": 0}
            )
            config.OPENROUTER_MODEL = "paid"
            with self.assertRaises(p.Unavailable):
                p.generate("test", {})
            self.assertEqual(send.call_count, 3)

    def test_stream_before_first_word(self):
        with patch.object(
            httpx,
            "stream",
            side_effect=[
                stream(code=429),
                stream('{"error":{"code":503}}'),
                stream(delta("Hello"), delta(" World"), "[DONE]"),
            ],
        ) as send:
            self.assertEqual(list(p.stream_answer("tutor", {})), ["Hello", " World"])
            self.assertEqual(send.call_count, 3)

    def test_no_mixed_answers(self):
        with patch.object(
            httpx,
            "stream",
            return_value=stream(delta("First"), '{"error":{"code":429}}'),
        ) as send:
            it = p.stream_answer("test", {})
            self.assertEqual(next(it), "First")
            with self.assertRaises(p.EventError):
                next(it)
            self.assertEqual(send.call_count, 1)

    def test_invalid_output_resume(self):
        with patch.object(
            httpx,
            "post",
            side_effect=[
                reply("bad"),
                reply('{"skills":[]}'),
                reply('{"skills":"Python"}'),
            ],
        ) as send:
            self.assertEqual(parse_cv("Test Candidate", True)["mode"], "AI")
            self.assertEqual(send.call_count, 3)

    def test_invalid_roadmap(self):
        plan = {
            "required": ["Python", "Git", "SQL", "APIs"],
            "summary": "Example plan",
            "phases": [
                {"title": "Practice", "tasks": ["Learn SQL", "Test SQL", "Run SQL"]}
            ]
            * 4,
        }
        with patch.object(
            httpx, "post", side_effect=[reply("{}"), reply(json.dumps(plan))]
        ) as send:
            d = self.client.post(
                "/api/analyze-profile", json={"role": "Backend Developer", "ai": True}
            ).json()
            self.assertEqual(d["mode"], "AI")
            self.assertEqual(send.call_count, 2)

    def test_gemini_alone(self):
        config.GROQ = config.OPENROUTER = ""
        r = self.client.get("/api/health")
        self.assertTrue(r.json()["ai"])
        self.assertNotIn("key2", r.text)
        with patch.object(httpx, "post", return_value=reply()) as send:
            self.assertEqual(p.generate("test", {}), "Working")
            self.assertEqual(send.call_args.args[0], p.URLS["gemini"])

    def test_no_provider_left(self):
        with patch.object(
            httpx, "stream", side_effect=[stream(code=503) for _ in range(3)]
        ):
            q = {
                "message": "Interview practice",
                "role": "Data Analyst",
                "ai": True,
                "gaps": [],
                "next_task": "Practice",
            }
            response = self.client.post("/api/chat/stream", json=q)
            result = json.loads(response.text.splitlines()[-1])["done"]
            self.assertTrue(result["fallback"])
            self.assertEqual(result["mode"], "Demo")

    def test_explicit_refusal(self):
        with patch.object(
            httpx,
            "stream",
            return_value=stream('{"choices":[{"finish_reason":"content_filter"}]}'),
        ) as send:
            with self.assertRaises(p.Rejected):
                list(p.stream_answer("test", {}))
            self.assertEqual(send.call_count, 1)

    def test_custom_order_and_isolated_key_check(self):
        config.ORDER = "gemini,gemini,groq"
        with patch.object(
            httpx, "post", side_effect=[reply(code=401), reply()]
        ) as send:
            with self.assertRaises(httpx.HTTPStatusError):
                p.generate("test", {}, only="gemini")
            self.assertEqual(send.call_count, 1)
            self.assertEqual(p.order(), ["gemini", "groq"])
