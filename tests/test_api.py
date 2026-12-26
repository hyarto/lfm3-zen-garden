import asyncio
import os
import tempfile
import unittest

from helpers import ROOT  # noqa: F401  (sets sys.path)

os.environ["ZEN_BACKEND"] = "mock"
os.environ["QWEN_IMG_URL"] = "off"
os.environ["ZEN_DB_PATH"] = os.path.join(tempfile.mkdtemp(), "api.sqlite3")

from fastapi.testclient import TestClient  # noqa: E402

import eval_emergence  # noqa: E402
import garden_server  # noqa: E402
from garden_api import sse_events  # noqa: E402

client = TestClient(garden_server.app)  # no context manager: background loop stays off


class ApiTests(unittest.TestCase):
    def test_legacy_endpoints(self):
        for url in ["/", "/health", "/api/state", "/api/events", "/api/residents/shuyu"]:
            self.assertEqual(client.get(url).status_code, 200, url)
        self.assertEqual(client.post("/api/control/step").status_code, 200)

    def test_interact(self):
        r = client.post("/api/gardener/interact", json={"prop": "t_well"})
        self.assertEqual((r.status_code, r.json()["id"]), (200, "t_well"))
        props = client.get("/api/state").json()["props"]
        self.assertGreaterEqual(props["count"]["t_well"], 1)
        self.assertEqual(client.post("/api/gardener/interact", json={"prop": "nope"}).status_code, 404)

    def test_command(self):
        r = client.post("/api/gardener/command",
                        json={"text": "Make it rain and tell Chamian I left a mysterious letter at the bridge"})
        self.assertEqual([a["type"] for a in r.json()["actions"]], ["weather", "whisper"])
        r = client.post("/api/gardener/command", json={"text": "敲钟，然后告诉数鱼说第九条鱼回来了"})
        self.assertEqual([a["type"] for a in r.json()["actions"]], ["bell", "whisper"])
        r = client.post("/api/gardener/command", json={"text": "leave a brass key at the bridge"})
        self.assertEqual(r.json()["actions"][0]["zone_id"], "koi_pond")
        self.assertEqual(client.post("/api/gardener/command", json={"text": "hmm"}).status_code, 422)

    def test_studio_history_export(self):
        r = client.post("/api/residents", json={"name": "<b>Lu</b>", "persona": "potter"})
        rid = r.json()["resident"]["id"]
        client.post("/api/control/step")
        self.assertIn("events", client.get("/api/history/tick/1").json())
        self.assertGreater(client.get("/api/history/range").json()["max_tick"], 0)
        page = client.get("/api/export/day/1?fmt=html").text
        self.assertNotIn("<b>Lu", page)
        self.assertEqual(client.get("/api/export/day/1").status_code, 200)
        self.assertEqual(client.delete(f"/api/residents/{rid}").status_code, 200)
        self.assertEqual(client.delete("/api/residents/shuyu").status_code, 400)

    def test_edit_profile(self):
        r = client.patch("/api/residents/fengling", json={"role_zh": "钟表匠"})
        self.assertEqual((r.status_code, r.json()["resident"]["role_zh"]), (200, "钟表匠"))
        self.assertEqual(client.patch("/api/residents/fengling", json={"color": "x"}).status_code, 400)
        self.assertEqual(client.patch("/api/residents/nobody", json={}).status_code, 404)
        self.assertEqual(client.post("/api/residents/fengling/reset").json()["resident"]["role_zh"], "修铃闲人")

    def test_goal_endpoints(self):
        self.assertIn("feed_koi", [a["id"] for a in client.get("/api/goal_options").json()["actions"]])
        url = "/api/residents/xingchi/goal"
        r = client.post(url, json={"title": "Find the map", "action": "visit", "zone_id": "book_hut"})
        self.assertEqual(r.json()["goal"]["status"], "active")
        self.assertEqual(client.post(url, json={"title": ""}).status_code, 400)
        self.assertEqual(client.get("/api/residents/xingchi").json()["goals"][0]["title"], "Find the map")
        self.assertEqual(client.post(url + "/finish", json={"status": "dropped"}).json()["goal"]["status"], "dropped")

    def test_sse_emits_change(self):
        async def first():
            async def connected():
                return False
            return await anext(sse_events(garden_server.engine, connected))
        self.assertIn("event: change", asyncio.run(first()))

    def test_eval_metrics(self):
        m = eval_emergence.run(20, "mock")
        self.assertEqual(m["turns"], 120)
        self.assertGreater(m["action_validity_rate"], 0)


if __name__ == "__main__":
    unittest.main()
