"""
Living ecology (weather that lasts leaves a mark) and simple crafting. Code decides what happens;
residents only get an action offered and a world that visibly changed.
"""
import re

MAX_LEVEL = 3
WET_STEP = 3     # consecutive wet ticks per moss / lotus level
DRY_STEP = 36    # consecutive dry ticks before one level fades
LEAF_STEP = 5    # windy ticks per leaf-pile level
SPAWN = 0.08     # chance per fair-weather tick that a missing ingredient turns up

MOSS = ["none", "a fresh green fuzz", "thick on the boulders", "velvet everywhere"]
LOTUS = ["none", "tiny buds", "one flower open", "in full bloom"]
LEAVES = ["light", "scattered", "drifting into piles", "deep crunchy piles"]

INGREDIENTS = {  # name: (name_zh, description, zone)
    "Pine Needles": ("松针", "A fragrant handful shaken down from the pavilion's pine.", "tea_pavilion"),
    "Bamboo Twig": ("细竹枝", "A straight dry twig, just the length of a chime bar.", "bamboo_path"),
    "Brass Scrap": ("铜片", "A curl of brass that rings when flicked.", "bamboo_path"),
}

RECIPES = {  # action id: (zone(s), ingredients, artifact, artifact_zh, description)
    "craft_tea": (("tea_pavilion",), ("Pine Needles",), "Pine-Needle Specialty Tea", "松针特调茶",
                  "Warm water and fallen pine needles; the pavilion smells of forest."),
    "craft_chime": (("bamboo_path",), ("Brass Scrap", "Bamboo Twig"), "New Wind Chime", "新风铃",
                    "Brass and bamboo, slightly lopsided, rings beautifully."),
    "bind_book": (("book_hut", "noticeboard"), (), "Book of Garden Rumors", "《花园流言录》",
                  "Real noticeboard slips stitched into a book by Moqian."),
}
_PATTERNS = {
    "craft_tea": r"\bcraft (?:\w+ )?(?:\w+ )?tea\b|松针茶|特调",
    "craft_chime": r"\b(?:craft|build|make) (?:a )?(?:new )?(?:wind )?chime\b|做风铃|做新风铃",
    "bind_book": r"\bbind(?:s|ing)? (?:the )?(?:\w+ )?book\b|装订",
    "sweep_leaves": r"\b(?:sweep|rake)(?:s|ing)? (?:\w+ )?(?:\w+ )?leaves\b|扫落叶|扫叶",
}
_SYSTEM_AUTHORS = ("Temple Bell", "???", "Garden Legend", "Gallery Club")
BOOK_NOTICES = 3


def craft_intent(action: str) -> str:
    text = (action or "").replace("_", " ").lower()
    if re.match(r"\s*(?:pin note|贴纸条|start ritual|发起仪式)", text):  # what a note says is not a deed
        return ""
    return next((k for k, p in _PATTERNS.items() if re.search(p, text)), "")


class EcologyMixin:
    def ecology(self) -> dict:
        return {"wet": 0, "dry": 0, "wind": 0, "moss": 0, "lotus": 0, "leaves": 0, **(self.db.get_kv("ecology") or {})}

    def _set_zone(self, zone_id: str, key: str, value):
        zone = next((z for z in self.db.list_zones() if z["id"] == zone_id), None)
        if zone and zone["state"].get(key) != value:
            self.db.update_zone_state(zone_id, {**zone["state"], key: value})

    def _grow(self, day: int, tick: int, weather: str):
        eco = self.ecology()
        before = dict(eco)
        if weather in ("rain", "sunshower"):
            eco["wet"], eco["dry"] = eco["wet"] + 1, 0
            if eco["wet"] % WET_STEP == 0:
                eco["moss"] = min(MAX_LEVEL, eco["moss"] + 1)
                eco["lotus"] = min(MAX_LEVEL, eco["lotus"] + 1)
        else:
            eco["wet"], eco["dry"] = 0, eco["dry"] + 1
            if eco["dry"] % DRY_STEP == 0:
                eco["moss"], eco["lotus"] = max(0, eco["moss"] - 1), max(0, eco["lotus"] - 1)
        if weather == "breeze":
            eco["wind"] += 1
            if eco["wind"] % LEAF_STEP == 0:
                eco["leaves"] = min(MAX_LEVEL, eco["leaves"] + 1)
        self.db.set_kv("ecology", eco)
        for key, zone, field, words, en, zh in (
                ("moss", "sand_court", "moss", MOSS, "Fresh moss has crept over the sand-court boulders.", "庭石上长出了新青苔。"),
                ("lotus", "koi_pond", "lotus", LOTUS, "The lotus in the koi pond is opening.", "锦鲤池的荷花鼓苞了。"),
                ("leaves", "bamboo_path", "fallen_leaves", LEAVES, "Leaves are piling up on the bamboo path.", "竹径上的落叶堆起来了。")):
            if eco[key] == before[key]:
                continue
            self._set_zone(zone, field, words[eco[key]])
            if eco[key] > before[key]:  # a milestone residents can notice
                self.db.set_kv("micro_event", {"en": en, "zh": zh, "zone_id": zone, "tick": tick})
        self._spawn_ingredients(tick, weather)

    def _spawn_ingredients(self, tick: int, weather: str):
        if weather not in ("breeze", "clear"):
            return
        have = {i["name"] for i in self.db.list_items()}
        zh = self.db.get_kv("lang", "en") == "zh"
        for name, (cn, desc, zone) in INGREDIENTS.items():
            recipe = next(r for r in RECIPES.values() if name in r[1])
            if have & {name, cn, recipe[2], recipe[3]}:
                continue
            if self.rng.random() < SPAWN:
                self.db.add_item(cn if zh else name, desc, zone, origin="ingredient", tick=tick)

    def _ingredients_for(self, action_id: str, zone_id: str, res: dict, items: list[dict]) -> list | None:
        """The items that would be used up, or None if this cannot be crafted here and now."""
        zones, needs, name, name_zh, _ = RECIPES[action_id]
        if zone_id not in zones or any(i["name"] in (name, name_zh) for i in items):
            return None
        if action_id == "bind_book":
            return [] if res["id"] == "moqian" and len(self._rumours()) >= BOOK_NOTICES else None
        used = []
        for need in needs:
            names = (need, INGREDIENTS[need][0])
            hit = next((i for i in items if i["name"] in names
                        and (i["holder_id"] == res["id"] or (not i["holder_id"] and i["zone_id"] == zone_id))), None)
            if not hit:
                return None
            used.append(hit)
        return used

    def _craft_offers(self, res: dict, zone: dict, items: list[dict]) -> list[tuple[str, str]]:
        labels = {"craft_tea": "craft_tea(做松针茶)", "craft_chime": "craft_chime(做新风铃)", "bind_book": "bind_book(装订流言录)"}
        out = [(k, labels[k]) for k in RECIPES if self._ingredients_for(k, zone["id"], res, items) is not None]
        if zone["id"] == "bamboo_path" and self.ecology()["leaves"] >= 2:
            out.append(("sweep_leaves", "sweep_leaves(扫落叶)"))
        return out

    def _rumours(self) -> list[str]:
        return [f"{n['author']}: {n['content']}" for n in self.db.list_notices(limit=40)
                if n["author"] not in _SYSTEM_AUTHORS and not n["content"].startswith("Welcome to")][:8]

    def _craft(self, action_id: str, res: dict, zone_id: str, items: list[dict], day: int, tick: int) -> str:
        """Do it. Returns the action detail, or "" if it is not possible."""
        zh = self.db.get_kv("lang", "en") == "zh"
        if action_id == "sweep_leaves":
            if zone_id != "bamboo_path" or not self.ecology()["leaves"]:
                return ""
            self.db.set_kv("ecology", {**self.ecology(), "leaves": 0, "wind": 0})
            self._set_zone(zone_id, "fallen_leaves", LEAVES[0])
            return "把落叶扫干净了" if zh else "swept the leaf piles off the path"
        used = self._ingredients_for(action_id, zone_id, res, items)
        if used is None:
            return ""
        _, _, name, name_zh, desc = RECIPES[action_id]
        for it in used:
            self.db.delete_item(it["id"])
            items.remove(it)
        if action_id == "bind_book":
            self.db.set_kv("rumor_book", self._rumours())
        label = name_zh if zh else name
        iid = self.db.add_item(label, desc, "book_hut" if action_id == "bind_book" else zone_id,
                               origin="crafted", tick=tick)
        items.append(next(i for i in self.db.list_items() if i["id"] == iid))
        if action_id == "craft_tea":
            self._set_zone(zone_id, "tea_pot", "pine_needle_tea")
        if action_id == "craft_chime":
            self._set_zone(zone_id, "chime", "chiming")
        who = res["name_zh" if zh else "name_en"]
        self.db.add_notice("Garden Legend", f"{who}做出了{label}！" if zh else f"{who} made something new: {label}!",
                           sim_day=day, tick=tick)
        self.db.add_memory(res["id"], day, f"我亲手做出了{label}。" if zh else f"I made the {label} with my own hands.",
                           kind="milestone", salience=0.9)
        return f"做出了{label}" if zh else f"made {label}"

    def _read_rumours(self, res: dict, zone_id: str, action: str, day: int) -> str:
        """Reading at the cabin once the book exists recalls a real past notice."""
        book = self.db.get_kv("rumor_book") or []
        if zone_id != "book_hut" or not book or not re.search(r"\bread|看|读", action.replace("_", " "), re.I):
            return ""
        line = self.rng.choice(book)
        zh = self.db.get_kv("lang", "en") == "zh"
        self._remember(res["id"], day, (f"《流言录》里写着——{line}" if zh else f"The Book of Rumors says {line}")[:200],
                       kind="rumour", salience=0.65)
        return f"读流言录：{line[:60]}" if zh else f"read in the Book of Rumors: {line[:60]}"
