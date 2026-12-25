import json
import os
import sqlite3
import tempfile
import unittest

from helpers import make_engine

import fakes
from garden_db import GardenDB
from garden_export import export_html, export_markdown
from illustrator import Illustrator


class IllustratorTests(unittest.TestCase):
    def setUp(self):
        self.url, self.server, self.log = fakes.serve({"/v1/images/generations": fakes.qwen_image})
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def test_chronicle_is_painted_pinned_next_morning_and_looked_at(self):
        eng = make_engine()
        eng.illustrator = Illustrator(eng.db, tempfile.mkdtemp(), self.url + "/v1/images/generations")
        eng.step_once()
        day1 = eng.generate_chronicle_now()["sim_day"]
        eng.illustrator.wait()
        chron = eng.db.list_chronicles()[0]
        self.assertTrue(os.path.isfile(chron["image_path"]))
        sent = json.loads(self.log[0][1])
        self.assertEqual((sent["size"], sent["response_format"]), ("768x768", "b64_json"))
        self.assertIn(chron["headline"], sent["prompt"])

        eng._pin_illustrations(day1, 9, 2)  # same day: not yet
        self.assertFalse(any(i["origin"] == "chronicle" for i in eng.db.list_items()))
        eng.db.execute("UPDATE residents SET zone_id='gallery_easel' WHERE id IN ('shuyu','moqian')")
        eng.db.set_kv("tick", 74)  # next morning
        prompts, real = [], eng.runner.generate_vision
        eng.runner.generate_vision = lambda p, path, **k: (prompts.append(p), real(p, path, **k))[1]
        eng.step_once()
        self.assertTrue(any("This painting shows YOU" in p for p in prompts))
        self.assertEqual(sum(i["origin"] == "chronicle" for i in eng.db.list_items()), 1)
        self.assertIn("data:image/png;base64,", export_html(eng.db, day1))
        self.assertIn("/drops/chronicle_day1.png", export_markdown(eng.db, day1))

    def test_rewriting_a_chronicle_keeps_its_picture(self):
        eng = make_engine()
        eng.db.save_chronicle(1, "a", "b")
        eng.db.execute("UPDATE chronicles SET image_path='x.png'")
        eng.db.save_chronicle(1, "c", "d")
        self.assertEqual(eng.db.list_chronicles()[0]["image_path"], "x.png")

    def test_offline_service_and_off_switch(self):
        eng = make_engine()
        eng.db.save_chronicle(1, "a", "b")
        bad = Illustrator(eng.db, tempfile.mkdtemp(), "http://127.0.0.1:1/v1/images/generations")
        bad.request(1)
        bad.wait()
        self.assertEqual(eng.db.list_chronicles()[0]["image_path"], "")
        os.environ["QWEN_IMG_URL"] = "off"
        self.addCleanup(os.environ.pop, "QWEN_IMG_URL", None)
        self.assertIsNone(Illustrator.from_env(eng.db, "/tmp"))

    def test_old_database_is_migrated(self):
        path = os.path.join(tempfile.mkdtemp(), "old.sqlite3")
        con = sqlite3.connect(path)
        con.execute("CREATE TABLE chronicles (sim_day INTEGER PRIMARY KEY, headline TEXT NOT NULL, "
                    "summary TEXT NOT NULL, poem TEXT NOT NULL DEFAULT '', created_at REAL NOT NULL)")
        con.execute("INSERT INTO chronicles VALUES (1,'h','s','p',0)")
        con.commit()
        con.close()
        GardenDB(path)
        self.assertEqual(GardenDB(path).list_chronicles()[0]["image_path"], "")


if __name__ == "__main__":
    unittest.main()
