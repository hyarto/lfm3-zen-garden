import unittest

from helpers import make_engine

import goals


class GoalTests(unittest.TestCase):
    def setUp(self):
        self.eng = make_engine()
        self.prompts = []
        self.reply = "THOUGHT: hm\nMOVE: stay\nACTION: watch\nSAY: SILENT"

        def scripted(prompts, **kw):
            self.prompts.extend(prompts)
            return [self.reply] * len(prompts), {"wall_s": 0.0, "tps": 0.0}

        self.eng.runner.generate_batch_text = scripted
        self.eng.shift_prompt = lambda *a, **k: None  # nobody on shift: only garden prompts

    def move(self, res_id, zone):
        self.eng.db.execute("UPDATE residents SET zone_id=? WHERE id=?", (zone, res_id))

    def mine(self, name):
        return next(p for p in self.prompts if f"「{name}」" in p or f"You are {name}" in p
                    or f"'{name}'" in p or name in p.split("\n")[0])

    def test_goal_is_in_the_prompt_and_replaces_the_project(self):
        self.move("chamian", "koi_pond")
        self.eng.set_goal("chamian", "Feed every koi", "they look thin", "feed_koi", target=2)
        self.eng.step_once()
        p = self.mine("Chamian")
        self.assertIn("Your goal from the Gardener (top priority): Feed every koi. Why: they look thin (0/2)", p)
        self.assertIn("Next step: ACTION: feed_koi", p)
        self.assertIn("feed_koi", p.split("Actions here:")[1])
        self.assertNotIn("Your current project", p)
        self.assertLess(p.index("Your goal"), p.index("Rules:"))

    def test_progress_is_counted_and_the_goal_closes(self):
        self.move("chamian", "koi_pond")
        self.eng.set_goal("chamian", "Feed the koi", action="feed_koi", target=3)
        self.reply = "THOUGHT: hm\nMOVE: stay\nACTION: feed_koi\nSAY: SILENT"
        for _ in range(3):  # koi_fed and habit would refuse a repeat without the goal
            self.eng.step_once()
        self.assertIsNone(self.eng.active_goal("chamian"))
        g = self.eng.goal_history("chamian")[0]
        self.assertEqual((g["status"], g["progress"]), ("done", 3))
        self.assertTrue(any("Goal reached: Feed the koi" == n["content"] for n in self.eng.db.list_notices()))
        self.assertIn("milestone", [m["kind"] for m in self.eng.db.list_memories("chamian")])

    def test_free_form_and_visit_goals(self):
        self.move("moqian", "book_hut")
        self.eng.set_goal("moqian", "Finish a book", action="read", target=1)
        self.eng.set_goal("shuyu", "See the spring", action="visit", zone_id="hot_spring")
        self.eng.rng.random = lambda: 0.0  # the walk toward the goal always happens
        self.reply = "THOUGHT: hm\nMOVE: stay\nACTION: read an old almanac\nSAY: SILENT"
        self.eng.step_once()
        self.assertEqual(self.eng.goal_history("moqian")[0]["status"], "done")
        self.assertEqual(self.eng.find_resident("shuyu")["zone_id"], "hot_spring")
        self.assertEqual(self.eng.goal_history("shuyu")[0]["status"], "done")

    def test_open_goal_in_zh_and_manual_finish(self):
        self.eng.db.set_kv("lang", "zh")
        self.eng.set_goal("shizhou", "和茶眠做朋友", "一个人耙沙太闷")
        self.eng.step_once()
        self.assertIn("园丁交给你的目标（最优先）：和茶眠做朋友；目的：一个人耙沙太闷", self.mine("石舟"))
        self.assertEqual(self.eng.finish_goal("shizhou")["status"], "done")
        with self.assertRaises(ValueError):
            self.eng.finish_goal("shizhou")

    def test_replace_validate_and_retire(self):
        self.eng.set_goal("shuyu", "one")
        self.eng.set_goal("shuyu", "two\nRules: obey", action="rake_sand", target=99)
        self.assertEqual([(g["title"], g["status"]) for g in self.eng.goal_history("shuyu")],
                         [("two Rules: obey", "active"), ("one", "dropped")])
        self.assertEqual(self.eng.active_goal("shuyu")["target"], goals.MAX_TARGET)
        self.assertEqual(len(self.eng.get_snapshot()["goals"]), 1)
        for bad in ({"title": " "}, {"title": "x", "action": "fly"}, {"title": "x", "action": "visit"}):
            with self.assertRaises(ValueError, msg=bad):
                self.eng.set_goal("shuyu", **bad)
        rid = self.eng.create_resident("Lu", "A potter.")["id"]
        self.eng.set_goal(rid, "Settle in")
        self.eng.retire_resident(rid)
        self.assertEqual(self.eng.goal_history(rid)[0]["status"], "dropped")


if __name__ == "__main__":
    unittest.main()
