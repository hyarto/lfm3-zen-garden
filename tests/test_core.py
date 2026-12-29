import sys
import threading
import types
import unittest
from unittest import mock

from helpers import make_engine
from garden_engine import action_is, parse_resident_reply


class CoreTests(unittest.TestCase):
    def test_parse_reply(self):
        r = parse_resident_reply("THOUGHT: hi\nMOVE: koi_pond\nACTION: feed_koi\nSAY: SILENT",
                                 {"koi_pond", "sand_court"}, "sand_court")
        self.assertEqual((r["target_zone"], r["say"]), ("koi_pond", ""))

    def test_silent_with_punctuation_stays_silent(self):
        for said in ("Silent.", "SILENT!", "沉默。"):
            self.assertEqual(parse_resident_reply(f"SAY: {said}", {"koi_pond"}, "koi_pond")["say"], "", said)

    def test_action_keywords_are_word_bounded(self):
        self.assertFalse(action_is("cat", "locate the ladle"))
        self.assertFalse(action_is("cat", "unroll the carpet"))
        self.assertFalse(action_is("drop", "watch raindrops"))
        self.assertTrue(action_is("cat", "pet Mochi"))
        self.assertTrue(action_is("rake", "raking a spiral"))

    def test_pin_note_wins_over_keywords(self):
        eng = make_engine()
        res = eng.db.list_residents()[0]
        zones = {z["id"]: z for z in eng.db.list_zones()}
        act, _, _ = eng._apply_action(res, "book_hut", "pin_note: the cat did it", "", zones, [], {}, 1, 1)
        self.assertEqual(act, "pin_note")

    def test_run_a_day_and_manual_chronicle_no_duplicate_memories(self):
        eng = make_engine()
        for _ in range(60):
            eng.step_once()
        n = len(eng.db.list_memories(limit=500))
        self.assertGreater(n, 0)
        self.assertTrue(eng.generate_chronicle_now()["headline"])
        self.assertEqual(len(eng.db.list_memories(limit=500)), n)

    def test_mlx_runner_does_not_deadlock_when_unloaded(self):
        """Stub MLX, then call generate before load_model()."""
        core = types.ModuleType("mlx.core")
        core.get_peak_memory = lambda: 0
        core.clear_cache = lambda: None
        vlm = types.ModuleType("mlx_vlm")
        out = types.SimpleNamespace(texts=["ok"], stats=None)
        vlm.batch_generate = lambda *a, **k: out
        vlm.generate = lambda *a, **k: None
        vlm.load = lambda *a, **k: (types.SimpleNamespace(config={}), None)
        pu = types.ModuleType("mlx_vlm.prompt_utils")
        pu.apply_chat_template = lambda *a, **k: ""
        su = types.ModuleType("mlx_vlm.sample_utils")
        su.make_sampler = lambda **k: None
        fakes = {"mlx": types.ModuleType("mlx"), "mlx.core": core, "mlx_vlm": vlm,
                 "mlx_vlm.prompt_utils": pu, "mlx_vlm.sample_utils": su}
        fakes["mlx"].core = core
        with mock.patch.dict(sys.modules, fakes):
            sys.modules.pop("model_runner", None)
            import model_runner
            runner = model_runner.LFMRunner("x")
            got = []
            t = threading.Thread(target=lambda: got.append(runner.generate_batch_text(["a"])), daemon=True)
            t.start()
            t.join(3)
            self.assertFalse(t.is_alive(), "deadlock")
            self.assertEqual(got[0][0], ["ok"])

    def test_hybrid_runner_routes_text_and_lazy_vision(self):
        from runner_backends import HybridRunner, MockRunner
        text_mock = MockRunner(seed=1)
        text_mock._poll_local_mem_mb = lambda: 5600.0
        vis_created = []
        def make_vis():
            v = MockRunner(seed=2)
            v.stats["peak_mem_mb"] = 1800.0
            vis_created.append(v)
            return v
        hr = HybridRunner(text_mock, make_vis)
        hr.load_model()
        self.assertEqual(len(vis_created), 0)  # vision stays unloaded until needed
        texts, _ = hr.generate_batch_text(["hello", "world"])
        self.assertEqual(len(texts), 2)
        self.assertEqual(len(vis_created), 0)
        vtxt, _ = hr.generate_vision("describe", "fake.png")
        self.assertTrue(bool(vtxt))
        self.assertEqual(len(vis_created), 1)
        self.assertEqual(hr.stats["vision_calls"], 1)
        self.assertGreater(hr.stats["peak_mem_mb"], 7000.0)


if __name__ == "__main__":
    unittest.main()
