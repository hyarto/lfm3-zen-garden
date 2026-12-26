"""
Multi-day, 3-clue mysteries. The world plants physical clues and cryptic notices; who finds them,
what they make of it and how it ends is up to the residents (and the model). No scripted answer.

State lives in kv "mystery"; finished ones become rows in `legends`.
"""
import intervention

ORIGIN = "clue"
MAX_TICKS = 144          # two simulated days, then it ends however it ends
MIN_TICKS = 6            # never solved the instant it starts
NOTICE_CHANCE = 0.6      # chance to notice a clue you are standing next to
GAP_DAYS = 2             # quiet days between mysteries (plus 0 or 1)

# clue: (zone, item_en, item_zh, what_it_looks_like_en, what_it_looks_like_zh)
MYSTERIES = {
    "tea_ladle": {
        "title": ("The Missing Tea Ladle", "失踪的茶勺"),
        "notice": ("The ladle is not where ladles sleep.", "茶勺不在茶勺该睡觉的地方。"),
        "clues": [("tea_pavilion", "Damp Ring", "水渍圈", "a wet ring shaped like a ladle's bowl", "一圈勺子形状的水渍"),
                  ("koi_pond", "Splintered Handle Chip", "勺柄木屑", "a bamboo splinter with tea stains", "带茶渍的竹屑"),
                  ("book_hut", "Smudged Bookmark", "污损书签", "a bookmark smelling of oolong", "一张带乌龙味的书签")],
    },
    "midnight_bell": {
        "title": ("Who Rang the Midnight Bell?", "谁敲了午夜钟？"),
        "notice": ("Twelve strokes? I counted thirteen.", "十二下？我数到了十三下。"),
        "clues": [("bamboo_path", "Frayed Red Cord", "磨损红绳", "a red cord chewed at one end", "一头被啃过的红绳"),
                  ("rain_veranda", "Sooty Paw Print", "煤灰爪印", "a small sooty print on a cushion", "蒲团上的小煤灰印"),
                  ("noticeboard", "Unsigned Apology", "匿名道歉条", "a scrap saying only 'sorry about the noise'", "只写着“吵到各位了”的纸片")],
    },
    "half_map": {
        "title": ("Half a Map Mochi Carried Home", "年糕叼回的半张地图"),
        "notice": ("Whoever owns half a map, the cat has opinions.", "丢了半张地图的那位，猫有话说。"),
        "clues": [("rain_veranda", "Torn Half Map", "半张地图", "a map torn down the middle, with tooth marks", "从中间撕开、带牙印的地图"),
                  ("sand_court", "Pressed Stone Cross", "石子十字", "pebbles laid out as a cross on the gravel", "白砂上摆成十字的石子"),
                  ("book_hut", "Margin Sketch", "页边草图", "an almanac margin sketch of three boulders", "旧历书页边画着三块石头")],
    },
    "ninth_scale": {
        "title": ("The Scale of the Ninth Koi", "第九条锦鲤的鳞片"),
        "notice": ("Something silver left the water last night.", "昨夜有个银色的东西离开了水面。"),
        "clues": [("koi_pond", "Silver Scale", "银色鳞片", "a silver scale larger than any koi here should have", "比任何一条锦鲤都大的银鳞"),
                  ("bamboo_path", "Wet Trail", "湿痕", "a thin wet trail leading uphill", "一道往高处去的细湿痕"),
                  ("gallery_easel", "Unfinished Sketch", "未完成的素描", "a sketch of a fish with no tail", "一条没画尾巴的鱼")],
    },
}


class MysteryMixin:
    def mystery(self) -> dict | None:
        return self.db.get_kv("mystery") or None

    def start_mystery(self, key: str = "") -> dict:
        """Plant three clues. Raises ValueError while another mystery is open."""
        with self._step_lock:
            return self._start_mystery(key)

    def _start_mystery(self, key: str = "") -> dict:
        from garden_engine import sim_clock
        if self.mystery():
            raise ValueError("A mystery is already unfolding")
        if key and key not in MYSTERIES:
            raise ValueError(f"Unknown mystery, expected one of {sorted(MYSTERIES)}")
        done = self.db.get_kv("mystery_history", [])
        fresh = [k for k in MYSTERIES if k not in done[-3:]]
        key = key or self.rng.choice(fresh or list(MYSTERIES))
        spec, tick = MYSTERIES[key], int(self.db.get_kv("tick", 0))
        day = sim_clock(tick)[0]
        zh = self.db.get_kv("lang", "en") == "zh"
        clues = []
        for zone, en, cn, look_en, look_zh in spec["clues"]:
            item = self.db.add_item(cn if zh else en, look_zh if zh else look_en, zone, origin=ORIGIN, tick=tick)
            clues.append({"item_id": item, "zone_id": zone, "found_by": []})
        m = {"key": key, "title_en": spec["title"][0], "title_zh": spec["title"][1], "clues": clues,
             "theories": [], "start_tick": tick, "start_day": day}
        self.db.set_kv("mystery", m)
        self.db.set_kv("mystery_history", (done + [key])[-12:])
        self.db.add_notice("???", spec["notice"][zh], sim_day=day, tick=tick)
        self.version += 1
        return m

    def _mystery_context(self, res: dict, zh: bool) -> list[str]:
        """Extra prompt lines: only what this resident has actually seen."""
        m = self.mystery()
        if not m:
            return []
        spec = MYSTERIES[m["key"]]
        mine = [spec["clues"][i] for i, c in enumerate(m["clues"]) if res["id"] in c["found_by"]]
        title = m["title_zh" if zh else "title_en"]
        if not mine:
            return [f"园子里有桩怪事：“{spec['notice'][1]}”" if zh else f"Something is odd in the garden: \"{spec['notice'][0]}\""]
        seen = "、".join(c[4] for c in mine) if zh else "; ".join(c[3] for c in mine)
        line = (f"谜案《{title}》。你亲眼见过：{seen}。可以说出猜测，或 pin_note: 贴出你的推理。" if zh else
                f"Mystery '{title}'. You saw: {seen}. Say your suspicion, or pin_note: your theory.")
        others = [t for t in m["theories"] if t["who"] != res["id"]]
        if others:
            line += (f" {others[-1]['name']}认为：{others[-1]['text']}" if zh else
                     f" {others[-1]['name']} thinks: {others[-1]['text']}")
        return [line]

    def _advance_mystery(self, step_events: list[dict], day: int, hh: int, tick: int, lang: str) -> list[dict]:
        m = self.mystery()
        if not m:
            due = self.db.get_kv("mystery_due", 2)  # the first one on day 2
            if day >= due and 7 <= hh < 18:
                self._start_mystery()
            return []
        zh = lang == "zh"
        spec = MYSTERIES[m["key"]]
        residents = {r["id"]: r for r in self.db.list_residents()}
        items = {i["id"]: i for i in self.db.list_items()}
        out = []
        for ev in step_events:
            res = residents.get(ev["resident_id"])
            if not res:
                continue
            knows = False
            for i, clue in enumerate(m["clues"]):
                item = items.get(clue["item_id"])
                if res["id"] in clue["found_by"]:
                    knows = True
                    continue
                near = item and (item["holder_id"] == res["id"]
                                 or (not item["holder_id"] and item["zone_id"] == res["zone_id"]))
                if near and self.rng.random() < NOTICE_CHANCE:
                    clue["found_by"].append(res["id"])
                    look = spec["clues"][i][4 if zh else 3]
                    self.db.add_memory(res["id"], day, f"我发现了{look}。" if zh else f"I found {look}.",
                                       kind="clue", salience=0.9)
                    out.append(self._emit(res, "", "find_clue", f"发现了{look}" if zh else f"notices {look}"))
                    break
            if knows and ev.get("say") and self.rng.random() < 0.5 and intervention.mentions(
                    ev["say"], self._clue_words(spec, zh)):
                m["theories"] = (m["theories"] + [{"who": res["id"], "name": ev["resident_name"],
                                                   "text": ev["say"][:160]}])[-6:]
        found = sum(bool(c["found_by"]) for c in m["clues"])
        age = tick - m["start_tick"]
        self.db.set_kv("mystery", m)  # keep this tick's finds even if the verdict call below fails
        if age >= MAX_TICKS or (found == len(m["clues"]) and age >= MIN_TICKS):
            out.append(self._resolve_mystery(m, day, tick, lang))
        return [e for e in out if e]

    @staticmethod
    def _clue_words(spec: dict, zh: bool) -> set[str]:
        import loop_score
        text = " ".join([spec["title"][zh]] + [c[1 + zh] + " " + c[3 + zh] for c in spec["clues"]])
        return loop_score.topic_words(text) - intervention.IGNORE

    def _resolve_mystery(self, m: dict, day: int, tick: int, lang: str) -> dict | None:
        zh = lang == "zh"
        spec = MYSTERIES[m["key"]]
        title = m["title_zh" if zh else "title_en"]
        residents = self.db.list_residents()
        score = {r["id"]: sum(r["id"] in c["found_by"] for c in m["clues"]) for r in residents}
        solver = max(residents, key=lambda r: (score[r["id"]], self.rng.random()))
        found = [spec["clues"][i][4 if zh else 3] for i, c in enumerate(m["clues"]) if c["found_by"]]
        event = None
        if score[solver["id"]]:
            theories = " / ".join(f"{t['name']}: {t['text']}" for t in m["theories"][-4:])
            prompt = (f"你是「{solver['name_zh']}」。性格：{solver['persona_zh']}\n谜案《{title}》。线索：{'、'.join(found)}。\n"
                      f"大家的猜测：{theories or '没有'}\n用一句话说出你认定的真相。" if zh else
                      f"You are {solver['name_en']}. Personality: {solver['persona_en']}\n"
                      f"Mystery: {title}. Clues: {'; '.join(found)}.\nTheories so far: {theories or 'none'}\n"
                      "Declare in ONE short spoken line what you believe really happened.")
            texts, _ = self.runner.generate_batch_text([prompt], max_tokens=70, temp=0.9, enable_thinking=False)
            from engine_social import _one_line, speaker_names
            verdict = _one_line(texts[0] if texts else "", speaker_names(residents))
            verdict = verdict or ("大概是猫干的。" if zh else "Probably the cat.")
            who = solver["name_zh" if zh else "name_en"]
            legend = (f"{title}：{who}断定——{verdict}" if zh else f"{title}: {who} declared, \"{verdict}\"")
            if len(found) < len(m["clues"]):
                legend += "（线索还没集齐）" if zh else " (with clues still missing)"
            event = self._emit(solver, verdict, "solve_mystery", f"《{title}》结案" if zh else f"closes the case: {title}")
        else:
            legend = f"{title}：始终没人发现任何线索。" if zh else f"{title}: nobody ever found a thing."
        legend = legend[:220]
        self.db.execute("INSERT INTO legends(sim_day, mystery, title, content) VALUES(?,?,?,?)",
                        (day, m["key"], title, legend))
        self.db.add_notice("Garden Legend", legend, sim_day=day, tick=tick)
        for r in residents:
            self.db.add_memory(r["id"], day, legend[:200], kind="legend", salience=0.75)
        for c in m["clues"]:  # the case is closed, tidy the clues away
            self.db.delete_item(c["item_id"])
        self.db.set_kv("mystery", None)
        self.db.set_kv("mystery_due", day + GAP_DAYS + self.rng.randint(0, 1))
        self.version += 1
        return event
