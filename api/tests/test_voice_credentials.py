import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from fooda import sarvam_voice
from fooda.main import create_app


class VoiceCredentialsTests(unittest.TestCase):
    def test_key_is_browser_scoped_and_removable(self):
        with TemporaryDirectory() as directory, patch.dict(os.environ, {"SARVAM_API_KEY": ""}):
            app = create_app(Path(directory) / "catalog.sqlite3")
            origin = {"Origin": "https://testserver"}
            with TestClient(app, base_url="https://testserver") as evaluator, TestClient(app) as guest:
                self.assertEqual(evaluator.get("/api/demo/voice").json(), {"enabled": False})
                key = "evaluator-test-key"
                saved = evaluator.post("/api/demo/voice/key", headers=origin, json={"key": key})
                self.assertEqual(saved.status_code, 204)
                cookie = saved.headers["set-cookie"].lower()
                for attribute in ("httponly", "secure", "samesite=strict"):
                    self.assertIn(attribute, cookie)
                self.assertNotIn(key, cookie)
                self.assertEqual(evaluator.get("/api/demo/voice/key").json(), {"connected": True})
                self.assertEqual(evaluator.get("/api/demo/voice").json(), {"enabled": True})
                self.assertEqual(guest.get("/api/demo/voice").json(), {"enabled": False})

                with patch("fooda.diner_voice.synthesize") as synthesize:
                    synthesize.side_effect = lambda *_: "test-audio" if sarvam_voice._subscription_key() == key else None
                    reply = evaluator.post("/api/demo/voice/greeting", json={"catalog": "izipizi"})
                    self.assertEqual(reply.json()["audio"], "test-audio")

                self.assertEqual(evaluator.delete("/api/demo/voice/key", headers=origin).status_code, 204)
                self.assertEqual(evaluator.get("/api/demo/voice").json(), {"enabled": False})

    def test_cross_origin_and_invalid_input_cannot_save_a_key(self):
        with TemporaryDirectory() as directory, TestClient(create_app(Path(directory) / "catalog.sqlite3")) as client:
            path = "/api/demo/voice/key"
            self.assertEqual(client.post(path, headers={"Origin": "https://other.test"}, json={"key": "test-key-example"}).status_code, 403)
            bad = client.post(path, headers={"Origin": "http://testserver"}, json={"key": ["misplaced-secret"]})
            self.assertEqual(bad.status_code, 400)
            self.assertNotIn("misplaced-secret", bad.text)
            self.assertEqual(client.get(path).json(), {"connected": False})
