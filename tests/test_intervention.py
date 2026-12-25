import unittest

from helpers import make_engine

import intervention
import world_rules


def turn(zone="koi_pond", kind="count_koi", say="The ninth ripple whispers again", i=0):
    return {"resident_id": "shuyu", "zone_id": zone, "action_type": kind, "action_detail": kind,
            "thought": "", "say": say, "id": i}


class AssessTests(unittest.TestCase):
    def test_levels(self):
        self.assertEqual(intervention.assess([turn()] * 3)["level"], 0)
        stuck = intervention.assess([turn()] * 10)
        self.assertEqual((stuck["level"], stuck["action"]), (3, "count_koi"))
        self.assertIn("ripple", stuck["hot"])
        topic_only = [turn(zone=f"z{i}", kind=f"k{i}") for i in range(10)]
        self.assertEqual(intervention.assess(topic_only)["level"], 1)

    def test_persona_rotates_and_avoids_the_hot_topic(self):
        res = {"id": "shuyu"}
        seen = {intervention.persona(res, False, t, set()) for t in range(0, 24, 3)}
        self.assertEqual(len(seen), 4)
        for t in range(24):
            self.assertNotIn("koi", intervention.persona(res, False, t, {"koi"}))
        guest = {"id": "guest_1", "persona_en": "potter", "persona_zh": "陶工"}
        self.assertEqual(intervention.persona(guest, False, 0, set()), "potter")


class EngineTests(unittest.TestCase):
    def loop(self, eng, n=10):
        for i in range(n):
            eng.db.add_event({**turn(), "tick": i, "sim_day": 1, "sim_time": "06:00", "weather": "clear",
                              "resident_name": "Shuyu"})

    def test_hot_topic_is_hidden_from_the_prompt_and_looper_is_moved(self):
        eng = make_engine()
        self.loop(eng)
        eng.db.add_notice("Moqian", "A ripple was seen.", sim_day=1, tick=1)
        eng.db.add_memory("shuyu", 1, "The ninth ripple is mine.", salience=1.0)
        eng.db.execute("UPDATE residents SET zone_id='koi_pond', last_say='The ninth ripple whispers' WHERE id='shuyu'")
        seen = []

        def fake(prompts, **_):
            seen.extend(prompts)
            return ["THOUGHT: hm\nMOVE: stay\nACTION: count_koi\nSAY: SILENT"] * len(prompts), {}

        eng.runner.generate_batch_text = fake
        eng.step_once()
        mine = next(p for p in seen if p.startswith("You are Shuyu"))
        self.assertNotIn("ripple whispers", mine)
        self.assertNotIn("A ripple was seen", mine)
        self.assertNotIn("ripple is mine", mine)
        self.assertNotEqual(next(r for r in eng.db.list_residents() if r["id"] == "shuyu")["zone_id"], "koi_pond")


class ThirstTests(unittest.TestCase):
    def test_cold_pot_hint_and_menu_order(self):
        import random
        need = {"thirst": 0.9, "boredom": 0.0}
        self.assertIn("brew_tea first", world_rules.hints(need, "tea_pavilion", "x", False, {"tea_pot": "cold"})[0])
        self.assertIn("drink_tea", world_rules.hints(need, "tea_pavilion", "x", False, {"tea_pot": "warm_oolong"})[0])
        menu = [("chat", ""), ("brew_tea", ""), ("drink_tea", "")]
        for seed in range(5):
            self.assertEqual(world_rules.offer(menu, need, {"tea_pot": "cold"}, set(), random.Random(seed))[0][0], "brew_tea")
            self.assertEqual(world_rules.offer(menu, need, {}, set(), random.Random(seed))[0][0], "drink_tea")


if __name__ == "__main__":
    unittest.main()
