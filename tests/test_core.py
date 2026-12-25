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


if __name__ == "__main__":
    unittest.main()
