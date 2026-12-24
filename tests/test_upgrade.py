"""Regression checks for Demo, study advice and résumé evidence."""

import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend import config, providers
from backend.advisor import REDIRECT
from backend.briefs import relevant
from backend.catalog import ROLES, match
from backend.graph import Profile, career_agent
from backend.main import app
from backend.resume import parse_cv


class Upgrade(unittest.TestCase):
    def setUp(self):
        flags = patch.multiple(
            config,
            ORDER="groq",
            GEMINI="",
            OPENROUTER="",
            GROQ="fake",
            PINE="",
            TOKEN="",
            REDIS="",
        )
        flags.start()
        self.addCleanup(flags.stop)
        self.client = TestClient(app, client=("study-fixture", 123))
        self.q = {
            "role": "Frontend Developer",
            "next_task": "Build a form",
            "gaps": [],
            "ai": True,
        }

    def test_questions_across_disciplines(self):
        with patch.object(
            providers, "generate", return_value="Detailed explanation"
        ) as model:
            for message in [
                "Explain differential equations",
                "Can you debug my SQL?",
                "What did the Renaissance change?",
                "Build a football score analysis project",
                "Can you expand on that?",
            ]:
                d = self.client.post(
                    "/api/chat",
                    json=dict(self.q, message=message, profile_context="Study plan"),
                ).json()
                self.assertEqual(d["mode"], "AI")
                prompt, data = model.call_args.args
                self.assertIn("academic", prompt)
                self.assertEqual(data["message"], message)
                self.assertEqual(data["profile_context"], "Study plan")

    def test_redirect(self):
        with patch.object(providers, "generate") as model:
            for message in ["Tell me a joke!", "Who won yesterday's football match?"]:
                d = self.client.post(
                    "/api/chat", json=dict(self.q, message=message)
                ).json()
                self.assertEqual(d["response"], REDIRECT)
                self.assertFalse(d["fallback"])
            model.assert_not_called()

    def test_demo_all_roles(self):
        with patch.object(providers, "generate") as model:
            for role in ROLES:
                p = Profile(role=role, background="PRIVATE CV", context="PRIVATE PDF")
                d = career_agent.invoke({"profile": p})["plan"]
                self.assertTrue(d["guide"], role)
                self.assertEqual(d["mode"], "Demo")
                self.assertNotIn("PRIVATE", str(d["steps"]))
                self.assertEqual(len(d["steps"]), 4)
            model.assert_not_called()

    def test_reference_filter(self):
        self.assertIsNone(match("Linux administrator"))
        self.assertEqual(match("Back-end Developer"), "Backend Developer")
        a = {"source": "Data-Science.pdf", "text": "Python SQL Backend Developer"}
        b = {"source": "Server notes", "text": "Backend Developer"}
        self.assertEqual(relevant("Backend Developer", [a, b]), [b])

    def test_ai_cannot_override_timeline(self):
        draft = {
            "required": ["Git", "Python", "Django", "SQL"],
            "summary": "Finish in 8 hours.",
            "phases": [
                {
                    "title": "Practice",
                    "tasks": ["Build an API", "Test an API", "Deploy an API"],
                }
            ]
            * 4,
        }
        with patch.object(providers, "generate", return_value=draft):
            d = career_agent.invoke(
                {"profile": Profile(role="Backend Developer", ai=True, hours=8)}
            )["plan"]
            self.assertEqual(d["mode"], "AI")
            total = sum(s["hours"] for s in d["steps"])
            self.assertEqual(total, d["totalHours"])
            self.assertIn(f"{total} hours of work", d["summary"])
            self.assertNotIn("Finish in 8 hours", d["summary"])

    def test_resume_evidence_survives_missing_ai_fields(self):
        cv = "Alex Lee\nEducation\nBTech GPA 9.1\nExperience\nIntern at Example\nProjects\nSmart tracker in Python\nCertifications\nCCNA"
        with patch.object(providers, "generate", return_value={"skills": "SQL"}):
            for ai in [False, True]:
                v = parse_cv(cv, ai)["extracted_data"]
                for k, val in {
                    "education": "9.1",
                    "name": "Alex Lee",
                    "experience": "Intern",
                    "projects": "Smart tracker",
                    "certifications": "CCNA",
                    "skills": "Python",
                }.items():
                    self.assertIn(val, v[k])

    def test_roadmap_stream(self):
        rows = self.read_events("analyze-profile", {"role": "Data Analyst"})
        self.assertEqual(
            [r["stage"] for r in rows[:-1]],
            ["profile_parser", "reference_search", "career_coach", "curriculum"],
        )
        self.assertEqual(rows[-1]["done"]["role"], "Data Analyst")

    def read_events(self, path, body):
        import json

        response = self.client.post("/api/" + path + "/stream", json=body)
        self.assertEqual(response.status_code, 200)
        return [json.loads(row) for row in response.text.splitlines()]

    def test_stream_preserves_chunks(self):
        with patch.object(
            providers, "stream_answer", return_value=iter(["Hello", "\n", "नमस्कार"])
        ):
            rows = self.read_events("chat", {**self.q, "message": "Hi"})
            self.assertEqual(len(rows), 4)
            self.assertEqual(rows[-1]["done"]["response"], "Hello\nनमस्कार")
            self.assertEqual(rows[-1]["done"]["mode"], "AI")

    def test_partial_answer_is_not_cached(self):
        def broken(*args):
            yield "First"
            raise ValueError

        with patch.object(providers, "stream_answer", broken):
            rows = self.read_events("chat", {**self.q, "message": "Explain inertia"})
            self.assertIn("error", rows[-1])
            self.assertEqual(rows[0]["delta"], "First")

    def test_stream_fallback(self):
        with patch.object(providers, "stream_answer", side_effect=ValueError):
            rows = self.read_events("chat", {**self.q, "message": "Interview practice"})
            self.assertTrue(rows[-1]["done"]["fallback"])
            self.assertIn("interview", rows[0]["delta"])

    def test_provider_stream_parses_events(self):
        with patch.object(providers.httpx, "stream") as transport:
            response = transport.return_value.__enter__.return_value
            response.iter_lines.return_value = [
                ": ping",
                "",
                'data: {"choices":[{"delta":{"role":"assistant"}}]}',
                'data: {"choices":[{"delta":{"content":"First"}}]}',
                'data: {"choices":[{"delta":{"content":" second"}}]}',
                "data: [DONE]",
            ]
            self.assertEqual(
                list(providers.stream_answer("Tutor", {"message": "Hi"})),
                ["First", " second"],
            )
            self.assertTrue(transport.call_args.kwargs["json"]["stream"])
