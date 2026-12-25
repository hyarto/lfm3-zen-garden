import os
import random
import sqlite3
import tempfile
import unittest

from helpers import make_engine
import agent_mind as mind
from garden_db import GardenDB


class MindTests(unittest.TestCase):
    def test_retrieval_prefers_relevant_over_newest(self):
        mems = [{"content": "The gravel was wet.", "sim_day": 3, "salience": 0.5},
                {"content": "Chamian lost the wooden ladle by the bridge.", "sim_day": 2, "salience": 0.5},
                {"content": "A moth visited.", "sim_day": 3, "salience": 0.5}]
        top = mind.retrieve_memories(mems, "ladle bridge Chamian", cur_day=3, k=1)
        self.assertIn("ladle", top[0]["content"])

    def test_gossip_stops_after_one_hop(self):
        rng = random.Random(0)
        first = mind.make_gossip([{"content": "I saw seven koi.", "kind": "reflection"}], "Shuyu", "en", rng)
        self.assertTrue(first.startswith("Heard from Shuyu"))
        self.assertIsNone(mind.make_gossip([{"content": first, "kind": "gossip"}], "Moqian", "en", rng))

    def test_repetitiveness(self):
        self.assertGreater(mind.repetitiveness(["the tea is warm today"] * 5), 0.5)
        self.assertEqual(mind.repetitiveness(["one two three four five", "six seven eight nine ten"]), 0.0)

    def test_project_completes_and_ritual_is_founded(self):
        eng = make_engine()
        res = [r for r in eng.db.list_residents() if r["id"] == "chamian"][0]
        for i in range(mind.PROJECT_GOAL):
            eng._advance_project(res, "brew_tea", 1, i)
        self.assertEqual(eng.db.list_memories("chamian")[0]["kind"], "milestone")
        zones = {z["id"]: z for z in eng.db.list_zones()}
        act, _, _ = eng._apply_action(res, "tea_pavilion", "start_ritual: Tea Contest", "", zones, [], {}, 1, 3)
        self.assertEqual(act, "start_ritual")
        self.assertEqual(eng.get_snapshot()["rituals"][0]["name"], "Tea Contest")

    def test_both_languages_run(self):
        eng = make_engine()
        eng.set_lang("zh")
        for _ in range(40):
            eng.step_once()
        self.assertEqual(eng.get_snapshot()["tick"], 40)

    def test_migrates_original_schema_without_data_loss(self):
        path = os.path.join(tempfile.mkdtemp(), "old.sqlite3")
        con = sqlite3.connect(path)
        con.execute("CREATE TABLE memories (id INTEGER PRIMARY KEY AUTOINCREMENT, resident_id TEXT NOT NULL,"
                    " sim_day INTEGER NOT NULL, kind TEXT NOT NULL DEFAULT 'reflection',"
                    " content TEXT NOT NULL, created_at REAL NOT NULL)")
        con.execute("INSERT INTO memories(resident_id, sim_day, content, created_at) VALUES('a',1,'old',0)")
        con.commit()
        con.close()
        GardenDB(path)
        db = GardenDB(path)  # idempotent
        self.assertEqual(db.list_memories("a")[0]["content"], "old")


if __name__ == "__main__":
    unittest.main()
