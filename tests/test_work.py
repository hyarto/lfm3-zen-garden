import os
import unittest

from helpers import make_engine

import maps
import work
from garden_engine import ZONES_SEED


class Choices:
    """Runner that always answers with one fixed ACTION."""
    model_name, loaded = "scripted", True

    def __init__(self, action, move="stay"):
        self.action, self.move, self.stats, self.prompts = action, move, {}, []

    def load_model(self):
        pass

    def generate_batch_text(self, prompts, **kw):
        self.prompts += prompts
        reply = f"THOUGHT: hm\nMOVE: {self.move}\nACTION: {self.action}\nSAY: SILENT"
        return [reply] * len(prompts), {"wall_s": 0.0, "tps": 0.0}


class Rules(unittest.TestCase):
    def test_intents(self):
        for text, want in [("go_to_work", "go"), ("skip_work", "skip"), ("slack_off", "slack"), ("nap", "lazy"),
                           ("work", "work"), ("摸鱼", "slack"), ("偷懒打盹", "lazy"), ("请假不去", "skip"),
                           ("去上工", "go"), ("feed_koi", "")]:
            self.assertEqual(work.work_intent(text), want, text)
        self.assertEqual(work.work_intent("brew_tea", work.JOBS["chamian"]), "work")

    def test_consequences_differ(self):
        out = {}
        for key, field in [("diligent", "work"), ("slacker", "slack"), ("lazy", "lazy"), ("absent", "absent")]:
            shift = work.new_shift(1)
            shift[field] = 9
            st, rep = work.settle(work.initial_state(), shift, 1)
            self.assertEqual(rep["verdict"], key)
            out[key] = (st["coins"], st["rep"])
        self.assertGreater(out["diligent"], out["slacker"])
        self.assertGreater(out["slacker"], out["lazy"])
        self.assertGreater(out["lazy"], out["absent"])

    def test_probation_suspension_and_hunger(self):
        shift = {**work.new_shift(1), "absent": 9}
        st = {**work.initial_state(), "rep": 10, "coins": 2}
        st, rep = work.settle(st, shift, 1)
        self.assertTrue(rep["suspended"])
        self.assertEqual(st["suspended_until"], 1 + work.SUSPEND_DAYS + 1)
        self.assertTrue(work.daily_upkeep(st)["hungry"])
        low, rep = work.settle({**work.initial_state(), "rep": 20}, {**work.new_shift(1), "work": 9}, 1)
        self.assertEqual(rep["pay"], work.WAGE // 2)

    def test_hours_worked_are_paid_even_in_a_bad_shift(self):
        _, rep = work.settle(work.initial_state(), {**work.new_shift(1), "work": 3, "lazy": 5}, 1)
        self.assertEqual((rep["verdict"], rep["pay"]), ("lazy", round(work.WAGE * 3 / 8)))

    def test_half_a_shift_counts_as_diligent(self):
        _, rep = work.settle(work.initial_state(), {**work.new_shift(1), "work": 4, "lazy": 4}, 1)
        self.assertEqual((rep["verdict"], rep["pay"]), ("diligent", work.WAGE))

    def test_every_job_zone_is_off_the_garden_map(self):
        ids = {z["id"] for z in ZONES_SEED}
        for job in work.JOBS.values():
            self.assertIn(job["zone"], ids)
            self.assertNotEqual(maps.map_of(job["zone"]), "garden")


class Engine(unittest.TestCase):
    def setUp(self):
        os.environ["ZEN_DIALOGUE_TURNS"] = "0"
        self.addCleanup(os.environ.pop, "ZEN_DIALOGUE_TURNS", None)

    def run_until(self, engine, tick):
        while int(engine.db.get_kv("tick", 0)) < tick:
            engine.step_once()

    def last(self, engine, rid, kind):
        return [e for e in engine.db.list_events(limit=200, resident_id=rid) if e["action_type"] == kind]

    def scripted(self, action, move="stay"):
        engine = make_engine()
        engine.runner = Choices(action, move)
        return engine

    def test_go_then_work_is_paid(self):
        engine = self.scripted("go_to_work")
        self.run_until(engine, 3)  # 07:00, chamian's shift starts
        res = {r["id"]: r for r in engine.db.list_residents()}
        self.assertEqual(res["chamian"]["zone_id"], "tea_shop")
        engine.runner.action = "work"
        self.run_until(engine, 12)  # 10:00
        st = engine.work_state("chamian")
        self.assertEqual(st["last"]["verdict"], "diligent")
        self.assertGreater(st["coins"], work.START_COINS)
        self.assertEqual(len(self.last(engine, "chamian", "shift_report")), 1)
        self.assertTrue(engine.db.query("SELECT * FROM work_log WHERE resident_id='chamian'"))

    def test_saying_work_beats_a_stray_move(self):
        engine = self.scripted("go_to_work")
        self.run_until(engine, 3)
        engine.runner.action, engine.runner.move = "work", "koi_pond"
        self.run_until(engine, 12)
        self.assertEqual(engine.work_state("chamian")["last"]["verdict"], "diligent")

    def test_ignoring_the_shift_is_absence(self):
        engine = self.scripted("daydream")
        self.run_until(engine, 12)
        self.assertEqual(engine.work_state("chamian")["last"]["verdict"], "absent")
        self.assertIn("never showed up", " ".join(n["content"] for n in engine.db.list_notices(limit=10)))

    def test_skip_is_declared_once_and_costs_less_than_absence(self):
        engine = self.scripted("skip_work")
        self.run_until(engine, 12)
        st = engine.work_state("chamian")
        self.assertEqual(st["last"]["verdict"], "skipped")
        self.assertGreater(st["rep"], work.START_REP + work.VERDICTS["absent"][0])

    def test_prompt_offers_choices_and_gardener_orders(self):
        engine = self.scripted("daydream")
        self.run_until(engine, 3)
        mine = [p for p in engine.runner.prompts if "WORK SHIFT" in p]
        self.assertTrue(mine and "go_to_work" in mine[0] and "skip_work" in mine[0])
        engine.gardener_work_order("chamian", "holiday")
        self.run_until(engine, 12)
        self.assertIsNone(engine.work_state("chamian")["last"])
        with self.assertRaises(ValueError):
            engine.gardener_work_order("nobody", "urge")

    def test_shift_turns_get_a_short_closed_choice_prompt(self):
        engine = self.scripted("daydream")
        self.run_until(engine, 3)
        ask = next(p for p in engine.runner.prompts if "WORK SHIFT" in p)
        for choice in work.AWAY:
            self.assertIn(choice, ask)
        self.assertNotIn("MOVE:", ask)  # nothing else competes with the decision
        self.assertNotIn("slack_off", ask)
        engine.runner.action = "go_to_work"
        self.run_until(engine, 4)
        engine.runner.prompts.clear()
        self.run_until(engine, 5)
        ask = next(p for p in engine.runner.prompts if "WORK SHIFT" in p)
        for choice in work.AT_POST:
            self.assertIn(choice, ask)

    def test_hooky_walks_off_and_is_not_asked_again(self):
        engine = self.scripted("play_hooky")
        self.run_until(engine, 3)
        res = next(r for r in engine.db.list_residents() if r["id"] == "chamian")
        self.assertIn(res["zone_id"], work.HOOKY_SPOTS)
        self.assertTrue(self.last(engine, "chamian", "play_hooky"))
        engine.runner.action = "daydream"
        engine.runner.prompts.clear()
        self.run_until(engine, 5)
        self.assertFalse([p for p in engine.runner.prompts if "You are Chamian" in p and "ACTION must be" in p])
        self.run_until(engine, 12)
        self.assertEqual(engine.work_state("chamian")["last"]["verdict"], "absent")

    def test_turning_up_after_calling_off_is_judged_on_the_work(self):
        engine = self.scripted("skip_work")
        self.run_until(engine, 3)
        engine.runner.action = "go_to_work"
        self.run_until(engine, 4)
        engine.runner.action = "work"
        self.run_until(engine, 12)
        st = engine.work_state("chamian")
        self.assertEqual(st["last"]["verdict"], "diligent")
        self.assertGreater(st["last"]["pay"], 0)

    def test_every_offered_id_is_understood(self):
        expected = {"work": "work", "slack_off": "slack", "nap": "lazy",
                    "go_to_work": "go", "skip_work": "skip", "play_hooky": "truant"}
        self.assertEqual(set(expected), set(work.AT_POST) | set(work.AWAY))
        for action, intent in expected.items():
            self.assertEqual(work.work_intent(action), intent, action)

    def test_mock_run_over_days_settles_every_job(self):
        engine = make_engine(seed=3)
        engine.rng.seed(3)
        self.run_until(engine, 160)
        self.assertEqual({r["resident_id"] for r in engine.db.query("SELECT * FROM work_log")}, set(work.JOBS))
        snap = engine.get_snapshot()
        self.assertEqual(len(snap["maps"]), 3)
        self.assertEqual(set(snap["work"]), set(work.JOBS))


if __name__ == "__main__":
    unittest.main()
