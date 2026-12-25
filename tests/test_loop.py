import unittest

from helpers import make_engine
import agent_mind as mind


class Spy:
    """Wraps the mock runner, records prompts and can force replies."""

    def __init__(self, inner, reply=None):
        self.inner, self.reply, self.prompts = inner, reply, []

    def __getattr__(self, k):
        return getattr(self.inner, k)

    def generate_batch_text(self, prompts, **kw):
        self.prompts.append(list(prompts))
        if self.reply is None:
            return self.inner.generate_batch_text(prompts, **kw)
        return [self.reply for _ in prompts], {"wall_s": 0.0, "tps": 0.0}


class LoopTests(unittest.TestCase):
    def test_residents_see_own_last_turn_and_failed_actions(self):
        eng = make_engine()
        eng.runner = Spy(eng.runner, "THOUGHT: hm\nMOVE: koi_pond\nACTION: rake_sand\nSAY: Lines today.")
        eng.step_once()
        eng.step_once()
        prompt = eng.runner.prompts[-1 if len(eng.runner.prompts[-1]) == 6 else -2][0]
        self.assertIn("You just did: rake_sand", prompt)
        self.assertIn("only works at sand_court", prompt)

    def test_repeated_line_is_suppressed(self):
        eng = make_engine()
        eng.runner = Spy(eng.runner, "THOUGHT: hm\nMOVE: stay\nACTION: nap\nSAY: The same old line again.")
        eng.step_once()
        eng.step_once()
        latest = [e for e in eng.db.list_events(limit=50) if e["tick"] == 2 and e["action_type"] != "reply"]
        self.assertTrue(latest)
        self.assertFalse(any(e["say"] for e in latest))

    def test_conversation_leaves_memories_and_relationships_use_names(self):
        eng = make_engine()
        for _ in range(30):
            eng.step_once()
        self.assertTrue(any(m["content"].startswith("Chatted with") for m in eng.db.list_memories(limit=500)))
        eng.db.bump_relationship("shizhou", "fengling", -9)
        eng.runner = Spy(eng.runner)
        eng.step_once()
        joined = "\n".join(p for batch in eng.runner.prompts for p in batch)
        self.assertIn("Fengling = rival of", joined)

    def test_offered_action_ids_change_the_world(self):
        eng = make_engine()
        zones = {z["id"]: z for z in eng.db.list_zones()}
        res = {r["id"]: r for r in eng.db.list_residents()}["chamian"]
        for action, zone, want in (("rake_sand", "sand_court", "rake_sand"), ("brew_tea", "tea_pavilion", "brew_tea"),
                                   ("drink_tea", "tea_pavilion", "drink_tea"), ("feed_koi", "koi_pond", "feed_koi"),
                                   ("count_koi", "koi_pond", "count_koi"), ("repair_chime", "bamboo_path", "repair_chime"),
                                   ("pet_cat", "rain_veranda", "pet_cat")):
            got = eng._apply_action(res, zone, action, "", zones, eng.db.list_items(), {}, 1, 1)[0]
            self.assertEqual(got, want, action)
        got = eng._apply_action(res, "koi_pond", "pet_cat", "", zones, eng.db.list_items(), {}, 1, 1)[0]
        self.assertEqual(got, "observe")  # Mochi is on the veranda
        eng.db.add_item("brass chime", "", "bamboo_path")
        got = eng._apply_action(res, "bamboo_path", "pick_up:brass chime", "", zones, eng.db.list_items(), {}, 1, 1)
        self.assertEqual(got[0], "pick_up")

    def test_duplicate_notes_are_not_repinned(self):
        eng = make_engine()
        eng.runner = Spy(eng.runner, "THOUGHT: hm\nMOVE: stay\nACTION: pin_note: Lost ladle\nSAY: SILENT")
        eng.step_once()
        eng.step_once()
        self.assertEqual(sum(n["content"] == "Lost ladle" for n in eng.db.list_notices(limit=50)), 1)

    def test_echo_helper(self):
        self.assertTrue(mind.is_echo("Nine. I checked.", ["nine, I checked"]))
        self.assertFalse(mind.is_echo("Tea?", ["The sand is ruined."]))


if __name__ == "__main__":
    unittest.main()
