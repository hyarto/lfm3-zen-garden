import random
import unittest

from helpers import make_engine

import ecology
import world_rules


def zone(eng, zid):
    return next(z for z in eng.db.list_zones() if z["id"] == zid)


class EcologyTests(unittest.TestCase):
    def test_lasting_rain_grows_moss_and_wind_piles_leaves_until_swept(self):
        eng = make_engine()
        for t in range(1, 7):
            eng._grow(1, t, "rain")
        self.assertEqual(zone(eng, "sand_court")["state"]["moss"], ecology.MOSS[2])
        self.assertEqual(zone(eng, "koi_pond")["state"]["lotus"], ecology.LOTUS[2])
        for t in range(10):
            eng._grow(1, t, "breeze")
        self.assertEqual(eng.ecology()["leaves"], 2)
        res = eng.db.list_residents()[0]
        self.assertIn(("sweep_leaves", "sweep_leaves(扫落叶)"), eng._craft_offers(res, zone(eng, "bamboo_path"), []))
        self.assertTrue(eng._craft("sweep_leaves", res, "bamboo_path", [], 1, 11))
        self.assertEqual(zone(eng, "bamboo_path")["state"]["fallen_leaves"], "light")


class CraftingTests(unittest.TestCase):
    def act(self, eng, rid, where, action):
        zones = {z["id"]: z for z in eng.db.list_zones()}
        res = next(r for r in eng.db.list_residents() if r["id"] == rid)
        return eng._apply_action(res, where, action, "", zones, eng.db.list_items(), {}, 1, 1)

    def names(self, eng):
        return {i["name"] for i in eng.db.list_items()}

    def test_pine_needle_tea_and_chime_use_up_their_parts(self):
        eng = make_engine()
        for name, where in (("Pine Needles", "tea_pavilion"), ("Brass Scrap", "bamboo_path"), ("Bamboo Twig", "bamboo_path")):
            eng.db.add_item(name, "", where, origin="ingredient")
        self.assertEqual(self.act(eng, "chamian", "tea_pavilion", "brew_tea")[0], "craft_tea")
        self.assertEqual(self.act(eng, "fengling", "bamboo_path", "craft_chime")[0], "craft_chime")
        self.assertLessEqual({"Pine-Needle Specialty Tea", "New Wind Chime"}, self.names(eng))
        self.assertFalse({"Pine Needles", "Brass Scrap", "Bamboo Twig"} & self.names(eng))
        self.assertEqual(self.act(eng, "fengling", "bamboo_path", "craft_chime")[0], "observe")  # one of a kind

    def test_moqian_binds_real_notices_and_others_can_read_them(self):
        eng = make_engine()
        self.assertEqual(self.act(eng, "moqian", "book_hut", "bind_book")[0], "observe")  # nothing to bind yet
        for i in range(3):
            eng.db.add_notice("Chamian", f"Lost ladle number {i}", sim_day=1, tick=i)
        self.assertEqual(self.act(eng, "moqian", "book_hut", "bind_book")[0], "bind_book")
        self.assertIn("Lost ladle", self.act(eng, "shuyu", "book_hut", "read the book")[1])
        self.assertTrue(any(m["kind"] == "rumour" for m in eng.db.list_memories("shuyu")))

    def test_new_action_ids_share_keys_with_replies(self):
        for key in list(ecology.RECIPES) + ["sweep_leaves"]:
            self.assertEqual(ecology.craft_intent(key), key)
            self.assertEqual(world_rules.offered_key(key), key)
            self.assertEqual(len(world_rules.offer([(key, "")], {"thirst": 0, "boredom": 0}, {}, set(), random.Random())), 1)

    def test_note_text_is_not_a_deed(self):
        self.assertEqual(ecology.craft_intent("pin_note: who will craft pine needle tea?"), "")
        self.assertEqual(ecology.craft_intent("贴纸条：谁想喝松针茶"), "")

    def test_wordless_events_keep_the_speech_bubble(self):
        eng = make_engine()
        eng.db.execute("UPDATE residents SET last_say='Mind the gravel.' WHERE id='shizhou'")
        res = next(r for r in eng.db.list_residents() if r["id"] == "shizhou")
        eng._emit(res, "", "find_clue", "notices a ring")
        self.assertEqual(next(r for r in eng.db.list_residents() if r["id"] == "shizhou")["last_say"], "Mind the gravel.")

    def test_long_run_stays_healthy(self):
        random.seed(5)
        eng = make_engine(seed=5)
        eng.rng.seed(5)
        for _ in range(230):  # the first mystery ends by tick 75 + MAX_TICKS
            eng.step_once()
        names = [i["name"] for i in eng.db.list_items() if i["origin"] in ("crafted", "ingredient")]
        self.assertEqual(len(names), len(set(names)))
        self.assertTrue(eng.db.query("SELECT * FROM legends"))


if __name__ == "__main__":
    unittest.main()
