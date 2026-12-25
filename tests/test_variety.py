import unittest

from helpers import make_engine
import agent_mind as mind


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


if __name__ == "__main__":
    unittest.main()
