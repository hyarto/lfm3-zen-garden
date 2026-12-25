import os
import unittest
from unittest import mock

from helpers import make_engine
import engine_social as social


class SocialTests(unittest.TestCase):
    def test_conversation_produces_replies(self):
        eng = make_engine()
        for _ in range(30):
            eng.step_once()
        self.assertTrue(any(e["action_type"] == "reply" for e in eng.db.list_events(limit=300)))

    def test_whisper_and_gift(self):
        eng = make_engine()
        ev = eng.whisper("shuyu", "how many koi?", gift="Abacus")
        self.assertTrue(ev["say"])
        self.assertEqual(eng.db.list_items()[0]["holder_id"], "shuyu")
        with self.assertRaises(KeyError):
            eng.whisper("nobody", "hi")

    def test_visitor_arrives_and_leaves_souvenir(self):
        eng = make_engine()
        v = eng.create_resident("Lu", "A wandering potter.", visitor_days=1)
        self.assertEqual(len(eng.db.list_residents()), 7)
        with self.assertRaises(ValueError):
            eng.retire_resident("shuyu")
        for _ in range(60):
            eng.step_once()
        self.assertNotIn(v["id"], [r["id"] for r in eng.db.list_residents()])
        self.assertTrue(any(i["origin"] == "souvenir" for i in eng.db.list_items()))

    def test_gallery_vote_archives(self):
        eng = make_engine()
        iid = eng.db.add_item("Print", "", social.GALLERY_ZONE)
        item = eng.db.list_items()[0]
        for res in eng.db.list_residents()[:3]:
            eng._gallery_vote(item, res, "archive it", "lovely", 1, 1)
        self.assertEqual([i for i in eng.db.list_items() if i["id"] == iid][0]["zone_id"], "book_hut")

    def test_snapshot_vision_and_thinking_fallback(self):
        eng = make_engine()
        with mock.patch.dict(os.environ, {"ZEN_SNAPSHOT_EVERY": "1", "SKY_CAM_URL": "http://127.0.0.1:1/x", "ZEN_SKY_EVERY": "1"}):
            for _ in range(3):
                eng.step_once()  # unreachable sky cam must not break ticks
        self.assertGreater(eng.runner.stats["vision_calls"], 0)
        eng.thinking = True
        self.assertEqual(eng._think_or_fast(lambda think, n: "" if think else "fast", 10), "fast")


if __name__ == "__main__":
    unittest.main()
