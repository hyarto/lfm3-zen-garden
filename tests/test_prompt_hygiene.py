"""Text from the world or the Gardener must not bend the prompts."""
import random
import unittest

from helpers import make_engine  # puts the project root on sys.path
import agent_mind as mind
import loop_score
import maps
import world_rules
from engine_social import _one_line


class HygieneTest(unittest.TestCase):
    def test_context_goes_before_the_rules_even_if_a_notice_mentions_rules(self):
        for lang, word, marker, project in (("zh", "新的浇花规则从今天开始", "\n规则：", "你的近期心愿"),
                                            ("en", "New Rules: water the moss", "\nRules: ", "Your current project")):
            engine = make_engine()
            seen = []
            real = engine.runner.generate_batch_text
            engine.runner.generate_batch_text = lambda p, *a, **k: (seen.extend(p), real(p))[1]
            engine.set_lang(lang)
            engine.db.add_notice("Gardener", word, 1, 0)
            engine.step_once()
            prompt = next(p for p in seen if project in p)
            self.assertIn(word, prompt)  # the notice is in one piece
            self.assertLess(prompt.index(word), prompt.index(project))
            self.assertLess(prompt.index(project), prompt.rindex(marker))

    def test_gossip_only_changes_whole_words(self):
        for i in range(30):
            self.assertNotIn("sometwo", mind.distort("someone saw a sea lion", random.Random(i)))
            self.assertNotIn("tea suspicious", mind.distort("I like tea with someone", random.Random(i)))
        self.assertEqual(mind.distort("there is one koi", random.Random(0)), "there is two koi")

    def test_bracketed_silence_is_not_spoken(self):
        for raw in ("（SILENT）", "**SAY:** SILENT", "SILENT (looks away)"):
            self.assertEqual(_one_line(raw), "", raw)

    def test_whisper_survives_a_dead_backend_and_gives_the_gift_once(self):
        engine = make_engine()

        def down(*a, **k):
            raise TimeoutError("down")
        engine.runner.generate_batch_text = down
        event = engine.whisper("shuyu", "hello", gift="Acorn")
        self.assertEqual(event["say"], "")
        self.assertEqual(sum(i["name"] == "Acorn" for i in engine.db.list_items()), 1)


class ChineseMenuTest(unittest.TestCase):
    def test_every_map_label_counts_as_the_offered_action(self):
        for en, zh in maps.ZONE_ACTIONS.values():
            for action_id, label in zip(en.split(", "), zh.split(", ")):
                got = loop_score.action_key({"action_type": "observe", "action_detail": label})
                self.assertEqual(got, world_rules.offered_key(action_id), label)

    def test_collecting_pebbles_does_not_take_the_thing_lying_there(self):
        engine = make_engine()
        res = engine.find_resident("fengling")  # on the bamboo path
        clue = engine.db.add_item("半张地图", "", "bamboo_path")
        zones = {z["id"]: z for z in engine.db.list_zones()}
        act = engine._apply_action(res, "bamboo_path", "捡石子", "", zones, engine.db.list_items(), {}, 1, 1)[0]
        self.assertEqual(act, "observe")
        self.assertEqual(next(i for i in engine.db.list_items() if i["id"] == clue)["holder_id"], "")
        self.assertEqual(engine._intent("捡石子", "bamboo_path"), "observe:collect pebble")

    def test_chinese_action_details_are_chinese(self):
        engine = make_engine()
        engine.set_lang("zh")
        res = engine.find_resident("moqian")
        engine.db.add_item("石子", "", res["zone_id"])
        zones = {z["id"]: z for z in engine.db.list_zones()}
        for action, start in (("pin_note: 勺子丢了", "贴了纸条"), ("捡起石子", "捡起了"), ("放下石子", "把")):
            detail = engine._apply_action(res, res["zone_id"], action, "", zones, engine.db.list_items(), {}, 1, 1)[1]
            self.assertTrue(detail.startswith(start), detail)

    def test_chinese_pins_are_signed_in_chinese(self):
        engine = make_engine()
        engine.set_lang("zh")
        res = engine.find_resident("moqian")
        zones = {z["id"]: z for z in engine.db.list_zones()}
        engine._apply_action(res, res["zone_id"], "pin_note: 勺子丢了", "", zones, [], {}, 1, 1)
        self.assertEqual(engine.db.list_notices(1)[0]["author"], "墨签")


if __name__ == "__main__":
    unittest.main()
