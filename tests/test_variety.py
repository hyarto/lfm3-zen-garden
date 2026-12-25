import unittest

from helpers import make_engine
import agent_mind as mind
import world_rules


def resident(eng, rid="shizhou"):
    return next(r for r in eng.db.list_residents() if r["id"] == rid)


class RecallTests(unittest.TestCase):
    def test_used_memories_cool_down_then_return(self):
        eng = make_engine()
        for i in range(4):
            eng.db.add_memory("shizhou", 1, f"memory number {i}")
        res = resident(eng)
        first = {m["id"] for m in eng._recall(res, [], [], [], 1, 10, False)}
        second = {m["id"] for m in eng._recall(res, [], [], [], 1, 11, False)}
        self.assertEqual((len(first), len(second), first & second), (3, 1, set()))
        later = eng._recall(res, [], [], [], 1, 11 + mind.MEMORY_COOLDOWN + 1, False)
        self.assertEqual(len(later), 3)

    def test_looping_resident_query_ignores_own_thought(self):
        eng = make_engine()
        eng.db.add_memory("shizhou", 1, "The raked spiral gravel was perfect", salience=0.5)
        for text in ("kettle steam", "moon over pond", "frog on leaf"):
            eng.db.add_memory("shizhou", 1, text, salience=0.6)
        res = dict(resident(eng), last_thought="raked spiral gravel perfect")
        top = lambda looping, tick: eng._recall(res, [], [], [], 1, tick, looping)[0]["content"]
        self.assertIn("spiral", top(False, 10))
        self.assertNotIn("spiral", top(True, 100))

    def test_similar_reflections_are_stored_once(self):
        eng = make_engine()
        self.assertTrue(eng._remember("shuyu", 1, "I counted nine koi under the bridge today.", "reflection"))
        self.assertFalse(eng._remember("shuyu", 2, "Today under the bridge I counted nine koi.", "reflection"))
        self.assertTrue(eng._remember("shuyu", 2, "Chamian brewed a strange tangerine tea.", "reflection"))


class WorldTests(unittest.TestCase):
    def act(self, eng, action, zone, rid="shizhou", tick=1):
        zones = {z["id"]: z for z in eng.db.list_zones()}
        res = resident(eng, rid)
        got = eng._apply_action(res, zone, action, "", zones, eng.db.list_items(), {}, 1, tick)
        eng.db.add_event({"tick": tick, "sim_day": 1, "sim_time": "06:00", "weather": "clear", "zone_id": zone,
                          "resident_id": rid, "resident_name": rid, "action_type": got[0], "action_detail": got[1]})
        return got

    def test_raking_perfect_sand_again_is_futile_until_it_is_ruined(self):
        eng = make_engine()
        self.assertEqual(self.act(eng, "rake_sand", "sand_court")[0], "rake_sand")
        kind, detail, _ = self.act(eng, "rake_sand", "sand_court")
        self.assertEqual(kind, "rake_sand")  # an encore still works, with a twist
        self.assertIn("stray curl", detail)
        kind, detail, _ = self.act(eng, "rake_sand", "sand_court")
        self.assertEqual(kind, "futile_rake_sand")
        self.assertIn("already perfect", detail)
        self.assertIn("already perfect", eng.db.get_kv("outcome:shizhou")["en"])
        eng._apply_rain_to_sand()
        self.assertEqual(self.act(eng, "rake_sand", "sand_court")[0], "rake_sand")

    def test_cat_walks_off_when_pestered(self):
        eng = make_engine()
        kinds = [self.act(eng, "pet_cat", "rain_veranda")[0] for _ in range(3)]
        self.assertEqual(kinds, ["pet_cat", "pet_cat", "futile_pet_cat"])
        self.assertNotEqual(eng.db.get_kv("cat_zone"), "rain_veranda")

    def test_free_actions_wear_out(self):
        eng = make_engine()
        kinds = [self.act(eng, "admire the stones", "sand_court")[0] for _ in range(3)]
        self.assertEqual(kinds, ["observe", "observe", "futile_observe:admire stones"])

    def test_needs_change_the_menu(self):
        import random
        menu = [("brew_tea", ""), ("drink_tea", ""), ("chat", "")]
        ids = lambda needs, state, recent: {a[0] for a in world_rules.offer(menu, needs, state, recent, random.Random(0))}
        calm = {"thirst": 0.1, "boredom": 0.0}
        self.assertEqual(ids(calm, {}, {"brew_tea"}), {"brew_tea", "chat"})
        bored = {"thirst": 0.9, "boredom": 0.9}
        self.assertEqual(ids(bored, {}, {"brew_tea", "observe:chat"}), {"drink_tea"})
        self.assertEqual(ids(bored, {"tea_pot": "cold"}, {"brew_tea"}), {"brew_tea", "chat"})  # real work stays

    def test_thirst_rises_and_drinking_clears_it(self):
        n = world_rules.update_needs({"thirst": 0.68, "boredom": 0.0}, "observe", 0, False)
        self.assertTrue(world_rules.hints(n, "koi_pond", "book_hut", False))
        self.assertEqual(world_rules.update_needs(n, "drink_tea", 0, False)["thirst"], 0.0)

    def test_world_reply_is_not_repeated_to_neighbours(self):
        eng = make_engine()
        eng.runner.generate_batch_text = lambda p, **k: (
            ["THOUGHT: hm\nMOVE: tea_pavilion\nACTION: drink_tea\nSAY: SILENT"] * len(p), {})
        for _ in range(3):
            eng.step_once()
        self.assertTrue(any(" — " in e["action_detail"] for e in eng.db.list_events(limit=50)))
        self.assertFalse(any(" — " in r["last_action"] for r in eng.db.list_residents()))


class VarietyTests(unittest.TestCase):
    def test_menu_ids_and_replies_share_keys_in_both_languages(self):
        import loop_score
        for offered, replies in (("admire_stones", ("admire the stones", "赏石")), ("read_notes", ("read_notes", "读告示")),
                                 ("watch_sky", ("watch_sky", "观云/观雨"))):
            for said in replies:
                got = loop_score.action_key({"action_type": "observe", "action_detail": said})
                self.assertEqual(got, world_rules.offered_key(offered), said)

    def test_projects_rotate_on_expiry_and_completion(self):
        eng = make_engine()
        first = eng.project_for("shizhou", 1)["title_en"]
        second = eng.project_for("shizhou", 1 + mind.PROJECT_DAYS)["title_en"]
        self.assertNotEqual(first, second)
        eng.db.execute("UPDATE projects SET progress=? WHERE resident_id='shizhou'", (mind.PROJECT_GOAL,))
        third = eng.project_for("shizhou", 2 + mind.PROJECT_DAYS)["title_en"]
        self.assertEqual(len({first, second, third}), 3)

    def test_quirk_is_occasional_and_action_order_varies(self):
        eng = make_engine()
        eng.rng.seed(3)
        zones = {z["id"]: z for z in eng.db.list_zones()}
        res = resident(eng)
        prompts = [eng._build_resident_prompt(res, zones, [res], [], [], [], [], [], 1, "06:00", "dawn",
                                              "clear", "koi_pond", "en", False) for _ in range(100)]
        with_quirk = sum("Quirk:" in p for p in prompts)
        self.assertTrue(5 < with_quirk < 40, with_quirk)
        menus = {p.split("Actions here: ")[1].split(". Feel")[0] for p in prompts}
        self.assertGreater(len(menus), 3)


if __name__ == "__main__":
    unittest.main()
