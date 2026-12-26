"""Shapes a small model really answers in."""
import unittest

from helpers import make_engine
from garden_engine import action_is, parse_chronicle, parse_resident_reply

ZONES = {"sand_court", "koi_pond", "tea_pavilion"}


def parse(raw):
    return parse_resident_reply(raw, ZONES, "sand_court")


class ReplyShapeTest(unittest.TestCase):
    def test_markdown_labels(self):
        r = parse("**THOUGHT:** hmm\n- **MOVE**: koi_pond\n**ACTION:** feed_koi\n**SAY:** hi")
        self.assertEqual((r["thought"], r["target_zone"], r["action"], r["say"]), ("hmm", "koi_pond", "feed_koi", "hi"))

    def test_everything_on_one_line(self):
        r = parse("THOUGHT: a MOVE: koi_pond ACTION: feed_koi SAY: hi")
        self.assertEqual((r["thought"], r["target_zone"], r["action"], r["say"]), ("a", "koi_pond", "feed_koi", "hi"))

    def test_move_by_name_first_mention_wins(self):
        self.assertEqual(parse("MOVE: 松风茶亭")["target_zone"], "tea_pavilion")
        self.assertEqual(parse("MOVE: Koi Pond & Bridge")["target_zone"], "koi_pond")
        self.assertEqual(parse("MOVE: tea_pavilion, then koi_pond")["target_zone"], "tea_pavilion")
        self.assertEqual(parse("MOVE: stay (not the koi_pond)")["target_zone"], "sand_court")

    def test_menu_brackets_are_removed_from_actions(self):
        self.assertEqual(parse("ACTION: pick_up:<Wooden Tea Ladle>")["action"], "pick_up:Wooden Tea Ladle")

    def test_silence_variants(self):
        for said in ("（SILENT）", "SILENT（不想说话）", "(silent)", "[SILENT]", "沉默。"):
            self.assertEqual(parse(f"SAY: {said}")["say"], "", said)
        self.assertEqual(parse("SAY: Silent night, eh?")["say"], "Silent night, eh?")
        self.assertEqual(parse("SAY: 好吧（叹气）")["say"], "好吧（叹气）")

    def test_field_lines_and_unfinished_reasoning_are_not_thoughts(self):
        self.assertEqual(parse("MOVE: stay\nACTION: nap")["thought"], "")
        self.assertEqual(parse("<think>\nOkay, the user wants")["thought"], "")


class CopiedTemplateTest(unittest.TestCase):
    def apply(self, action, say=""):
        engine = make_engine()
        res = engine.find_resident("moqian")
        zones = {z["id"]: z for z in engine.db.list_zones()}
        before = len(engine.db.list_notices(limit=50))
        out = engine._apply_action(res, res["zone_id"], action, say, zones, [], {}, 1, 1)
        return engine, out, engine.db.list_notices(limit=50)[:len(engine.db.list_notices(limit=50)) - before]

    def test_copied_note_slot_is_not_pinned(self):
        for action in ("pin_note:<贴纸条", "pin_note:<short note>"):
            self.assertEqual(self.apply(action)[2], [], action)
        self.assertEqual(self.apply("pin_note:<贴纸条>", "勺子丢了")[2][0]["content"], "勺子丢了")
        self.assertEqual(self.apply("pin_note:<the kettle sings>")[2][0]["content"], "the kettle sings")

    def test_copied_ritual_slot_founds_nothing(self):
        for action in ("start_ritual:<新仪式名", "start_ritual:<name of a new garden ritual>"):
            self.assertEqual(self.apply(action)[0].db.query("SELECT * FROM rituals"), [], action)


class DropWordsTest(unittest.TestCase):
    def test_place_as_a_noun_keeps_hold(self):
        for text in ("admire the place", "sit in my favourite place", "drop by the tea house"):
            self.assertFalse(action_is("drop", text), text)
        for text in ("drop:Stone", "place the stone down", "put down the ladle", "放下石子"):
            self.assertTrue(action_is("drop", text), text)


class ChronicleShapeTest(unittest.TestCase):
    def test_poem_on_the_lines_below_its_label(self):
        parts = parse_chronicle("**HEADLINE:** 茶\nSUMMARY: 一。\n二。\nPOEM: \n茶凉了就泡，\n数数沙里的水，\n闲话随风散。")
        self.assertEqual(parts["HEADLINE"], ["茶"])
        self.assertEqual(parts["SUMMARY"], ["一。", "二。"])
        self.assertEqual(" / ".join(parts["POEM"]), "茶凉了就泡， / 数数沙里的水， / 闲话随风散。")

    def test_one_line_poem_is_unchanged(self):
        self.assertEqual(parse_chronicle("POEM: a / b / c")["POEM"], ["a / b / c"])


if __name__ == "__main__":
    unittest.main()
