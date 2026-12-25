import unittest

from helpers import make_engine

import mysteries


class MysteryTests(unittest.TestCase):
    def test_every_mystery_uses_three_real_zones(self):
        from garden_engine import ZONES_SEED
        zones = {z["id"] for z in ZONES_SEED}
        for spec in mysteries.MYSTERIES.values():
            self.assertEqual(len({c[0] for c in spec["clues"]}), 3)
            self.assertTrue({c[0] for c in spec["clues"]} <= zones)

    def test_clues_are_found_and_the_case_becomes_a_legend(self):
        eng = make_engine()
        eng.start_mystery("tea_ladle")
        with self.assertRaises(ValueError):
            eng.start_mystery()
        self.assertEqual(sum(i["origin"] == "clue" for i in eng.db.list_items()), 3)
        for tick, zone in enumerate(["tea_pavilion", "koi_pond", "book_hut"] * 6, start=1):
            eng.db.execute("UPDATE residents SET zone_id=?", (zone,))
            res = eng.db.list_residents()[0]
            eng._advance_mystery([{"resident_id": res["id"], "resident_name": "x", "say": ""}], 1, 9, tick, "en")
            if not eng.mystery():
                break
        self.assertIsNone(eng.mystery())
        legend = eng.db.query("SELECT * FROM legends")[0]
        self.assertIn("Missing Tea Ladle", legend["content"])
        self.assertFalse(any(i["origin"] == "clue" for i in eng.db.list_items()))
        self.assertTrue(any(m["kind"] == "legend" for m in eng.db.list_memories("shuyu")))
        self.assertGreater(eng.db.get_kv("mystery_due"), 2)

    def test_prompt_shows_only_what_the_resident_saw(self):
        eng = make_engine()
        m = eng.start_mystery("half_map")
        res = eng.db.list_residents()[0]
        self.assertNotIn("tooth marks", " ".join(eng._mystery_context(res, False)))
        m["clues"][0]["found_by"] = [res["id"]]
        eng.db.set_kv("mystery", m)
        self.assertIn("tooth marks", " ".join(eng._mystery_context(res, False)))

    def test_unfound_mystery_times_out_and_new_ones_start_by_themselves(self):
        eng = make_engine()
        eng.start_mystery("ninth_scale")
        eng._advance_mystery([], 3, 9, mysteries.MAX_TICKS, "en")
        self.assertIn("nobody", eng.db.query("SELECT content FROM legends")[0]["content"])
        eng._advance_mystery([], eng.db.get_kv("mystery_due"), 9, 500, "en")
        self.assertIsNotNone(eng.mystery())


if __name__ == "__main__":
    unittest.main()
