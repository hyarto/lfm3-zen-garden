"""The tick must survive a flaky or limited model backend."""
import os
import unittest
from unittest import mock

from fakes import png_bytes, serve
from helpers import make_engine
from runner_backends import MockRunner, OpenAIRunner


class Failing(MockRunner):
    text_fails = vision_fails = False

    def generate_batch_text(self, *a, **k):
        if self.text_fails:
            raise TimeoutError("backend down")
        return super().generate_batch_text(*a, **k)

    def generate_vision(self, *a, **k):
        if self.vision_fails:
            raise RuntimeError("cannot read image")
        return super().generate_vision(*a, **k)


def failing_engine():
    engine = make_engine()
    engine.runner = Failing(1)
    return engine


class ResilienceTest(unittest.TestCase):
    def test_bad_picture_does_not_stall_the_garden(self):
        engine = failing_engine()
        engine.runner.vision_fails = True
        path = os.path.join(os.path.dirname(engine.db.db_path), "bad.png")
        with open(path, "wb") as f:
            f.write(b"not an image")
        item = engine.db.add_item("Photo", "", "tea_pavilion", image_path=path)
        for tick in range(1, 6):
            out = engine.step_once()
            self.assertEqual(out["tick"], tick)
            self.assertEqual(out["stats"]["vision_calls"], 0)
        self.assertGreaterEqual(engine.db.get_kv(f"visfail:{item}"), 3)  # gave up after a few tries

    def test_picture_is_not_marked_seen_when_the_tick_fails(self):
        engine = failing_engine()
        path = os.path.join(os.path.dirname(engine.db.db_path), "ok.png")
        with open(path, "wb") as f:
            f.write(png_bytes())
        item = engine.db.add_item("Photo", "", "tea_pavilion", image_path=path)
        engine.runner.text_fails = True
        with self.assertRaises(TimeoutError):
            engine.step_once()
        self.assertEqual(next(i for i in engine.db.list_items() if i["id"] == item)["inspected_by"], [])

    def test_retried_midnight_tick_charges_upkeep_once(self):
        engine = failing_engine()
        engine.db.set_kv("tick", 53)  # the next tick is 00:00 of day 2
        coins = engine.work_state("chamian")["coins"]
        engine.runner.text_fails = True
        for _ in range(3):
            with self.assertRaises(TimeoutError):
                engine.step_once()
        engine.runner.text_fails = False
        engine.step_once()
        self.assertEqual(engine.work_state("chamian")["coins"], coins - 6)

    def test_extras_failing_after_the_tick_do_not_lose_it(self):
        engine = make_engine()

        def boom(*a):
            raise TimeoutError("late failure")
        engine.db.set_kv("tick", 52)
        engine.step_once()  # one day-1 turn for the chronicle to report
        engine._conversation = boom
        engine._advance_mystery = boom
        out = engine.step_once()
        self.assertEqual(out["tick"], 54)
        self.assertTrue(engine.db.list_chronicles())  # midnight work still happened

    def test_change_made_during_generation_survives(self):
        engine = make_engine()

        class Poked(MockRunner):
            def generate_batch_text(self, prompts, *a, **k):
                if len(prompts) > 1:
                    engine._set_zone("tea_pavilion", "gift", "left mid-tick")
                    return ["THOUGHT: x\nMOVE: tea_pavilion\nACTION: brew_tea\nSAY: SILENT"] * len(prompts), {}
                return super().generate_batch_text(prompts)
        engine.runner = Poked(1)
        engine.db.set_kv("tick", 40)
        engine.step_once()
        state = next(z for z in engine.db.list_zones() if z["id"] == "tea_pavilion")["state"]
        self.assertEqual(state.get("gift"), "left mid-tick")

    def test_poke_during_generation_reaches_the_next_tick(self):
        engine = make_engine()
        seen = []

        class Poked(MockRunner):
            def generate_batch_text(self, prompts, *a, **k):
                seen.append(prompts)
                if len(seen) == 1:
                    engine.interact("m_owl")
                return super().generate_batch_text(prompts)
        engine.runner = Poked(1)
        engine._conversation = lambda *a: []
        owl = engine.db.get_kv("micro_event")
        self.assertIsNone(owl)
        engine.step_once()
        event = engine.db.get_kv("micro_event")
        self.assertEqual(event["tick"], 1)
        self.assertLessEqual(2 - event["tick"], 1)  # still fresh for the prompts of tick 2

    def test_urging_brings_back_a_resident_playing_hooky(self):
        engine = make_engine()
        engine.db.set_kv("tick", 3)  # 07:00, Chamian's shift
        state = engine.work_state("chamian")
        state["shift"] = {"day": 1, "work": 0, "slack": 0, "lazy": 0, "absent": 1, "travel": 0,
                          "skipped": False, "truant": True, "caught": 0}
        engine._save_work("chamian", state)
        self.assertEqual(engine._work_offers(engine.find_resident("chamian"), 1, 7), ([], False))
        engine.gardener_work_order("chamian", "urge")
        offers, _ = engine._work_offers(engine.find_resident("chamian"), 1, 7)
        self.assertIn("go_to_work", [o[0] for o in offers])

    def test_wage_treats_do_not_pile_up(self):
        engine = make_engine()
        zones = {z["id"]: z for z in engine.db.list_zones()}
        for day in (1, 2, 4):
            state = engine.work_state("chamian")
            state.update(coins=100, shift={"day": day, "work": 3, "slack": 0, "lazy": 0, "absent": 0, "travel": 0,
                                           "skipped": False, "truant": False, "caught": 0})
            engine._save_work("chamian", state)
            engine._settle_shifts([engine.find_resident("chamian")], zones, day, 23, day, "zh")
        self.assertEqual(sum(i["name"] == "桂花糕" for i in engine.db.list_items()), 1)

    def test_a_picture_is_voted_into_the_cabin_once(self):
        engine = make_engine()
        iid = engine.db.add_item("Picture", "", "gallery_easel")
        item = next(i for i in engine.db.list_items() if i["id"] == iid)  # one snapshot, as in a tick
        for res in engine.db.list_residents():
            engine._gallery_vote(item, res, "archive", "nice", 1, 1)
        self.assertEqual(sum("voted into" in n["content"] for n in engine.db.list_notices(50)), 1)

    def test_background_loop_retries_a_failed_model_load(self):
        engine = make_engine()
        engine.db.set_kv("speed", "paused")
        calls = []

        def load():
            calls.append(1)
            if len(calls) == 1:
                raise OSError("weights not there yet")
            engine.stop_background()
        engine.runner.load_model = load
        with mock.patch("garden_engine.LOAD_RETRY_S", 0.01):
            engine._loop()
        self.assertEqual(len(calls), 2)

    def test_one_lost_reply_only_skips_that_resident(self):
        engine = make_engine()

        class Partial(MockRunner):
            def generate_batch_text(self, prompts, *a, **k):
                texts, stats = super().generate_batch_text(prompts)
                if len(prompts) > 1:
                    texts[0] = ""
                return texts, stats
        engine.runner = Partial(1)
        before = engine.db.list_residents()[0]
        out = engine.step_once()
        self.assertEqual(len([e for e in out["events"] if e["action_type"] != "reply"]), 5)
        self.assertEqual(engine.db.list_residents()[0]["zone_id"], before["zone_id"])

    def test_openai_runner_keeps_the_replies_that_arrived(self):
        def chat(body):
            if b"bad" in body:
                return 400, "text/plain", b"nope"
            return 200, "application/json", b'{"choices":[{"message":{"content":"hi"}}]}'
        url, srv, _ = serve({"/v1/chat/completions": chat})
        try:
            runner = OpenAIRunner(url + "/v1", "m")
            self.assertEqual(runner.generate_batch_text(["good", "bad"])[0], ["hi", ""])
            with self.assertRaises(Exception):
                runner.generate_batch_text(["bad", "bad"])
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main()
