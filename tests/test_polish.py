import unittest

from helpers import make_engine

from engine_social import _one_line, strip_speaker
from garden_engine import move_target, parse_resident_reply

ZONES = {"sand_court", "koi_pond", "tea_pavilion", "book_hut"}
NAMES = ("Shuyu", "数鱼", "Chamian")


class SpeakerPrefixTests(unittest.TestCase):
    def test_strips_known_names_only(self):
        for raw in ("Shuyu: The koi could be.", "**Shuyu**: The koi could be.", "shuyu says: The koi could be.",
                    "Chamian: Shuyu: The koi could be.", 'Shuyu (quietly): "The koi could be."'):
            self.assertEqual(_one_line(raw, NAMES), "The koi could be.", raw)
        self.assertEqual(strip_speaker("数鱼：第九条。", NAMES), "第九条。")
        for keep in ("Lost: one ladle.", "Shuyu, the koi are back.", "Shuyu is right: nine."):
            self.assertEqual(strip_speaker(keep, NAMES), keep)

    def test_silent_after_prefix(self):
        self.assertEqual(_one_line("Shuyu: SILENT", NAMES), "")


class WalkFallbackTests(unittest.TestCase):
    def parse(self, action, move="stay"):
        return parse_resident_reply(f"THOUGHT: x\nMOVE: {move}\nACTION: {action}\nSAY: SILENT", ZONES, "sand_court")

    def test_action_names_a_destination(self):
        for action, zone in (("walk_to_tea_pavilion", "tea_pavilion"), ("head back to the koi pond", "koi_pond"),
                             ("go to the Old Book Cabin and read", "book_hut"), ("去松风茶亭", "tea_pavilion"),
                             ("tea_pavilion", "tea_pavilion")):
            self.assertEqual(self.parse(action)["target_zone"], zone, action)

    def test_no_false_moves(self):
        for action in ("pin_note: meet at tea_pavilion", "watch the koi pond", "go on raking", "walk_to_moon"):
            self.assertEqual(self.parse(action)["target_zone"], "sand_court", action)

    def test_explicit_move_wins(self):
        self.assertEqual(self.parse("walk_to_tea_pavilion", "koi_pond")["target_zone"], "koi_pond")
        self.assertIsNone(move_target("daydream", ZONES))

    def test_walking_is_not_counting_koi(self):
        engine = make_engine()
        res = engine.db.list_residents()[0]
        zones = {z["id"]: z for z in engine.db.list_zones()}
        kind, _, _ = engine._apply_action(res, "koi_pond", "walk_to_koi_pond", "", zones, [], {}, 1, 1)
        self.assertEqual(kind, "walk")


if __name__ == "__main__":
    unittest.main()
