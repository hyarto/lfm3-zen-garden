import os
import re
import unittest

from helpers import ROOT, make_engine

from maps import map_of
from props import PROPS


class PropTests(unittest.TestCase):
    def test_poke_is_noticed_once_per_tick_but_always_animates(self):
        e = make_engine()
        first, again = e.interact("g_shishi"), e.interact("g_shishi")
        self.assertTrue(first["noticed"])
        self.assertFalse(again["noticed"])
        self.assertEqual(e.props_state()["count"]["g_shishi"], 2)
        ev = e.db.get_kv("micro_event")
        self.assertEqual((ev["zone_id"], ev["zh"]), ("tea_pavilion", PROPS["g_shishi"][3]))

    def test_resident_in_that_zone_hears_it(self):
        e = make_engine()
        e.interact("g_frog")
        res = dict(e.db.list_residents()[0], zone_id="koi_pond")
        tick = int(e.db.get_kv("tick", 0))
        self.assertIn(PROPS["g_frog"][3], e._extra_context(res, 9, tick + 1, "zh"))

    def test_item_drops_once_while_it_lies_there(self):
        e = make_engine()
        self.assertEqual(e.interact("g_pine")["item"], "Pine Needles")
        e.db.set_kv("tick", int(e.db.get_kv("tick", 0)) + 1)
        self.assertIsNone(e.interact("g_pine")["item"])
        self.assertEqual([i["zone_id"] for i in e.db.list_items() if i["name"] == "Pine Needles"], ["tea_pavilion"])

    def test_at_most_two_finds_lie_in_a_zone(self):
        e = make_engine()
        got = [e.interact(p)["item"] for p in ("t_dog", "t_hens", "t_veg")]
        self.assertEqual(got, [None, "Brown Egg", "Fat Radish"])
        e.db.add_item("Old Key", "", "workshop", origin="gardener")
        self.assertEqual(sum(i["origin"] == "prop" for i in e.db.list_items()), 2)
        e.db.set_kv("tick", int(e.db.get_kv("tick", 0)) + 1)
        e.db.set_kv("props", {})
        self.assertIsNone(e.interact("t_hens")["item"])

    def test_zone_state_bell_and_cat(self):
        e = make_engine()
        e.interact("g_fishfood")
        self.assertTrue(next(z for z in e.db.list_zones() if z["id"] == "koi_pond")["state"]["koi_fed"])
        e.interact("g_bell")
        self.assertEqual(e.db.list_notices()[0]["author"], "Temple Bell")
        e.db.set_kv("cat_zone", "book_hut")
        e.interact("mochi")
        self.assertEqual(e.db.get_kv("micro_event")["zone_id"], "book_hut")

    def test_unknown_prop(self):
        with self.assertRaises(KeyError):
            make_engine().interact("nope")

    def test_ids_match_the_art_and_maps(self):
        with open(os.path.join(ROOT, "static", "props.js"), encoding="utf-8") as f:
            drawn = set(re.findall(r"\bP\('([a-z_]+)'", f.read()))
        self.assertEqual(drawn, set(PROPS))
        prefix = {"g": "garden", "t": "town", "m": "mountain"}
        for pid, spec in PROPS.items():
            if spec[0] and pid[:2] in ("g_", "t_", "m_"):
                self.assertEqual(map_of(spec[0]), prefix[pid[0]], pid)


if __name__ == "__main__":
    unittest.main()
