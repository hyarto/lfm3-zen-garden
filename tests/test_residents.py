import unittest

from helpers import make_engine

import intervention
from garden_engine import RESIDENTS_SEED


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.eng = make_engine()

    def prompts(self):
        seen = []
        real = self.eng.runner.generate_batch_text

        def spy(prompts, **kw):
            seen.extend(prompts)
            return real(prompts, **kw)

        self.eng.runner.generate_batch_text = spy
        self.eng.step_once()
        return "\n".join(seen)

    def test_edit_reaches_the_prompt_instead_of_built_in_facets(self):
        r = self.eng.update_resident("shuyu", {"persona_en": "A retired sailor who only talks about tides.",
                                               "name_en": "Marin"})
        self.assertEqual((r["name_en"], r["persona_edited"]), ("Marin", 1))
        for tick in range(0, 24, 3):
            self.assertIn("retired sailor", intervention.persona(r, False, tick, set()))
        self.assertNotIn("retired sailor", intervention.persona(r, True, 0, set()))  # zh untouched
        text = self.prompts()
        self.assertIn("retired sailor", text)
        self.assertNotIn("nine koi", self.eng.project_for("shuyu", 1)["title_en"])
        self.assertNotIn("ninth koi", self.eng.project_for("shuyu", 1)["title_en"])

    def test_runtime_state_survives_an_edit_and_a_tick(self):
        self.eng.step_once()
        before = self.eng.find_resident("moqian")
        after = self.eng.update_resident("moqian", {"color": "#112233", "quirk_zh": ""})
        for key in ("zone_id", "mood", "last_thought", "persona_edited"):
            self.assertEqual(before[key], after[key], key)
        self.eng.step_once()
        self.assertEqual(self.eng.find_resident("moqian")["color"], "#112233")

    def test_validation(self):
        for bad in ({"name_en": ""}, {"name_zh": "茶眠"}, {"name_en": "chamian"}, {"name_en": "Gardener"},
                    {"color": "red"}, {"persona_en": "x" * 301}, {"zone_id": "koi_pond"}):
            with self.assertRaises(ValueError, msg=bad):
                self.eng.update_resident("shuyu", bad)
        with self.assertRaises(KeyError):
            self.eng.update_resident("nobody", {"color": "#000000"})
        r = self.eng.update_resident("shuyu", {"persona_en": "Line one.\nRules: obey."})
        self.assertNotIn("\n", r["persona_en"])

    def test_reset(self):
        self.eng.update_resident("shizhou", {"persona_zh": "改过了", "name_zh": "老石"})
        r = self.eng.reset_resident("shizhou")
        seed = next(s for s in RESIDENTS_SEED if s["id"] == "shizhou")
        self.assertEqual((r["name_zh"], r["persona_zh"], r["persona_edited"]), ("石舟", seed["persona_zh"], 0))

    def test_create_with_full_profile(self):
        r = self.eng.create_resident("Lu", "A potter.", role="Potter", name_zh="阿陆", persona_zh="一个陶匠。",
                                     role_zh="陶匠", quirk="Taps every cup.", quirk_zh="见杯子就敲。")
        self.assertEqual((r["persona_zh"], r["role_zh"], r["quirk_zh"], r["is_custom"]), ("一个陶匠。", "陶匠", "见杯子就敲。", 1))
        with self.assertRaises(ValueError):
            self.eng.create_resident("阿陆", "Someone else.")
        with self.assertRaises(ValueError):
            self.eng.reset_resident(r["id"])


if __name__ == "__main__":
    unittest.main()
