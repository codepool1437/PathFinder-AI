import json
import unittest
import uuid
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient

from backend import config, providers
from backend.catalog import ROLES
from backend.ingest import FILES
from backend.main import app


class Planner(unittest.TestCase):
    def setUp(self):
        config_patch = patch.multiple(
            config,
            ORDER="groq",
            GEMINI="",
            OPENROUTER="",
            GROQ="",
            PINE="",
            REDIS="",
            TOKEN="",
        )
        config_patch.start()
        self.addCleanup(config_patch.stop)
        self.client = TestClient(app, client=(str(uuid.uuid4()), 50))
        self.profile = {
            "role": "Frontend Developer",
            "skills": ["reactjs", "CSS", "css"],
            "hours": 6,
        }
        self.q = {
            "role": "Frontend Developer",
            "message": "next step",
            "gaps": ["Testing"],
            "next_task": "Write a test.",
        }

    def plan(self, **kwargs):
        r = self.client.post("/api/analyze-profile", json=self.profile | kwargs)
        self.assertEqual(r.status_code, 200)
        return r.json()

    def test_roles(self):
        for role in ROLES:
            p = self.plan(role=role)
            self.assertEqual(len(p["steps"]), 4)
            self.assertEqual(sum(len(s["tasks"]) for s in p["steps"]), 12)
            self.assertEqual(p["required"], ROLES[role][0].split("|"))

    def test_gap_aliases(self):
        p = self.plan(jd="React, TypeScript and PostgreSQL")
        self.assertEqual(p["skills"], ["React", "CSS"])
        self.assertNotIn("React", p["missing"])
        self.assertIn("PostgreSQL", p["missing"])

    def test_hours(self):
        self.assertGreater(
            self.plan(hours=2)["steps"][-1]["end"],
            self.plan(hours=20)["steps"][-1]["end"],
        )

    def test_limits(self):
        for body in [
            {"role": " "},
            {"role": "Manager", "hours": 0},
            {"role": "Data Scientist", "hours": 41},
        ]:
            self.assertEqual(
                self.client.post("/api/analyze-profile", json=body).status_code, 422
            )
        self.assertEqual(
            self.client.post(
                "/api/chat", json=self.q | {"message": "x" * 4001}
            ).status_code,
            422,
        )

    def test_no_secrets(self):
        config.GROQ = "fake"
        self.assertNotIn("fake", self.client.get("/api/health").text)

    def test_pdf(self):
        for f in [b"not a PDF", b"%PDF-BOGUS"]:
            self.assertEqual(
                self.client.post(
                    "/api/profile/extract", files={"file": ("cv.pdf", f)}
                ).status_code,
                400,
            )
        with (config.ROOT / "tests" / "example.pdf").open("rb") as f:
            r = self.client.post(
                "/api/profile/extract", files={"file": ("guide.pdf", f)}
            )
            self.assertEqual(r.status_code, 200)
            self.assertTrue(r.json()["text"])

    def test_big_file(self):
        self.assertEqual(
            self.client.post(
                "/api/profile/extract", files={"file": ("cv.pdf", b"1" * 5300001)}
            ).status_code,
            413,
        )

    def test_advisor(self):
        self.assertIn(
            "Write a test",
            self.client.post("/api/chat", json=self.q).json()["response"],
        )

    def test_fallback(self):
        config.GROQ = "fake"
        config.PINE = "fake"
        with (
            patch.object(providers, "retrieve", side_effect=ConnectionError()),
            patch.object(providers, "generate", return_value={}),
        ):
            p = self.plan(ai=True)
            self.assertEqual(p["mode"], "Demo")
            self.assertEqual(len(p["warnings"]), 2)
        with patch.object(providers, "generate", side_effect=TimeoutError()):
            self.assertEqual(
                self.client.post("/api/chat", json=self.q | {"ai": True}).json()[
                    "mode"
                ],
                "Demo",
            )

    def test_groq_and_retrieval_contract(self):
        config.GROQ = "fake"
        config.PINE = "fake"
        example = {
            "required": ["A", "B", "C", "D"],
            "summary": "This is a sample response.",
            "phases": [
                {
                    "title": "Title",
                    "tasks": ["Build this", "Test this", "Document this"],
                }
            ]
            * 4,
        }
        result = Mock()
        result.json.return_value = {
            "choices": [{"message": {"content": json.dumps(example)}}]
        }
        with (
            patch("backend.providers.httpx.post", return_value=result) as post,
            patch.object(
                providers,
                "retrieve",
                return_value=[
                    {"source": "test guide", "text": "Frontend Developer guide excerpt"}
                ],
            ),
        ):
            p = self.plan(ai=True)
            self.assertEqual(p["mode"], "AI")
            self.assertIn("test guide", p["sources"])
            self.assertIn(
                "guide excerpt", post.call_args.kwargs["json"]["messages"][1]["content"]
            )
            result.json.return_value = {
                "choices": [{"message": {"content": "A short answer."}}]
            }
            self.assertEqual(
                self.client.post("/api/chat", json=self.q | {"ai": True}).json()[
                    "response"
                ],
                "A short answer.",
            )
            result.json.return_value = {
                "choices": [{"message": {"content": '{"skills":"SQL"}'}}]
            }
            with (config.ROOT / "tests" / "example.pdf").open("rb") as f:
                r = self.client.post(
                    "/api/profile/extract?ai=true", files={"file": ("cv.pdf", f)}
                )
                self.assertIn("SQL", r.json()["extracted_data"]["skills"])

    def test_cache(self):
        config.REDIS = "https://example.invalid"
        config.TOKEN = "fake"
        result = Mock()
        result.json.return_value = {"result": "OK"}
        header = {"X-Workspace": str(uuid.uuid4())}
        with patch("backend.providers.httpx.post", return_value=result) as post:
            self.assertTrue(
                self.client.post("/api/chat", json=self.q, headers=header).json()[
                    "saved"
                ]
            )
            cmd = post.call_args.kwargs["json"]
            self.assertEqual(cmd[-2:], ["EX", 86400])
            result.json.return_value = {"result": cmd[2]}
            self.assertEqual(
                len(
                    self.client.get("/api/chat/history", headers=header).json()[
                        "messages"
                    ]
                ),
                2,
            )
            self.client.delete("/api/chat/history", headers=header)
            self.assertEqual(post.call_args.kwargs["json"][0], "DEL")

    def test_opt_in(self):
        config.GROQ = "fake"
        with patch("backend.providers.httpx.post") as post:
            self.plan()
            self.client.post("/api/chat", json=self.q)
            post.assert_not_called()

    def test_separate_profiles(self):
        self.plan(skills=["React"])
        self.assertIn("React", self.plan(skills=[])["missing"])
        self.assertFalse(any("cv" in filename.lower() for filename in FILES))

    def test_custom_role(self):
        self.assertTrue(self.plan(role="Accountant", jd="Excel")["warnings"])


if __name__ == "__main__":
    unittest.main()
