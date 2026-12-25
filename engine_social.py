"""
Engine features layered on GardenEngine: conversation micro-loop, whispers, resident studio,
travelling visitors, gallery easel votes, self-snapshots and the sky mirror.
"""
import io
import os
import re
import uuid
import urllib.request

import agent_mind as mind
import intervention
from snapshot import render_zone

GALLERY_ZONE = "gallery_easel"
VOTE_QUORUM = 3
MAX_RESIDENTS = 10
_SILENT = ("", "silent", "none", "(silent)", "沉默", "无", "-")


def strip_speaker(line: str, names: tuple = ()) -> str:
    """Drop an echoed "Shuyu: " prefix. Only known names, so "Lost: one ladle" survives."""
    known = "|".join(re.escape(n) for n in sorted(filter(None, names), key=len, reverse=True))
    if not known:
        return line
    prefix = (rf"^\s*[\[(<*「【]*\s*(?:{known})\s*[\])>*」】]*"
              rf"(?:\s+(?:says?|said|replies|replied)|\s*[(（][^)）]{{0,30}}[)）]|说|回答)?\s*[*]*\s*[:：][*]*\s*")
    while True:
        cut = re.sub(prefix, "", line, count=1, flags=re.I)
        if cut == line:
            return line.strip("\"'`“” ")
        line = cut


def _one_line(raw: str, names: tuple = ()) -> str:
    for line in (raw or "").splitlines():
        if re.match(r"^\s*(?:THOUGHT|MOVE|ACTION|内心独白|移动|动作)\s*[:：]", line, re.I):
            continue  # a small model sometimes answers in the 4-line tick format
        line = re.sub(r"^(?:SAY|REPLY|发言|回复)\s*[:：]\s*", "", line.strip(), flags=re.I)
        line = strip_speaker(line.strip("\"'`“”<> "), names).strip("\"'`“”<> ")
        if line:
            return "" if line.lower().rstrip(".。") in _SILENT else line[:220]
    return ""


def speaker_names(residents) -> tuple:
    return tuple(r[k] for r in residents for k in ("name_en", "name_zh")) + ("Gardener", "园丁")


class SocialMixin:
    def _persona(self, res: dict, zh: bool) -> str:
        hot = intervention.assess(self.db.list_events(limit=30, resident_id=res["id"]))["hot"]
        return intervention.persona(res, zh, int(self.db.get_kv("tick", 0)), hot)

    # ---- events helper
    def _emit(self, res: dict, say: str, action_type: str, detail: str, thought: str = "", vision: bool = False) -> dict:
        from garden_engine import sim_clock
        tick = int(self.db.get_kv("tick", 0))
        day, _, _, t_str, _ = sim_clock(tick)
        lang = self.db.get_kv("lang", "en")
        ev = {"tick": tick, "sim_day": day, "sim_time": t_str, "weather": self.db.get_kv("weather", "breeze"),
              "zone_id": res["zone_id"], "resident_id": res["id"],
              "resident_name": res["name_zh" if lang == "zh" else "name_en"], "thought": thought,
              "moved_from": "", "moved_to": "", "action_type": action_type, "action_detail": detail,
              "say": say, "vision_used": vision}
        ev["id"] = self.db.add_event(ev)
        if say:  # a wordless event (find_clue, look_around) keeps the speech bubble
            self.db.execute("UPDATE residents SET last_say=? WHERE id=?", (say, res["id"]))
        self.version += 1
        return ev

    # ---- conversation micro-loop
    def _conversation(self, step_events: list[dict], lang: str) -> list[dict]:
        turns = int(os.environ.get("ZEN_DIALOGUE_TURNS", "2"))
        if turns <= 0:
            return []
        residents = {r["id"]: r for r in self.db.list_residents()}
        # prefer lines that name a neighbour, otherwise start one occasionally
        openers = []
        for ev in step_events:
            for other in step_events:
                if ev["say"] and other is not ev and other["zone_id"] == ev["zone_id"] and other["resident_id"] in residents:
                    o = residents[other["resident_id"]]
                    named = o["name_en"].lower() in ev["say"].lower() or o["name_zh"] in ev["say"]
                    openers.append((named, ev, o))
        named = [o for o in openers if o[0]]
        if not named and (not openers or self.rng.random() > 0.35):
            return []
        _, ev, listener = self.rng.choice(named or openers)
        speaker, line, out = residents[ev["resident_id"]], ev["say"], []
        opener, partner = speaker, listener
        said = [line]
        heard = [f"{speaker['name_zh' if lang == 'zh' else 'name_en']}: {line}"]
        for _ in range(turns):
            aff = next((r["affinity"] for r in self.db.list_relationships(listener["id"])
                        if r["res_b"] == speaker["id"]), 0.0)
            if lang == "zh":
                prompt = (f"你是「{listener['name_zh']}」。性格：{self._persona(listener, True)}\n"
                          f"你对{speaker['name_zh']}的态度：{mind.feeling(aff, True)}\n"
                          "对话：\n" + "\n".join(heard[-4:]) +
                          "\n接一句简短自然的话（要有新内容，别复述），或 SILENT。")
            else:
                prompt = (f"You are {listener['name_en']}. Personality: {self._persona(listener, False)}\n"
                          f"Your view of {speaker['name_en']}: {mind.feeling(aff, False)}\n"
                          "Conversation so far:\n" + "\n".join(heard[-4:]) +
                          "\nReply with ONE short spoken line that adds something new (do not repeat), or SILENT.")
            texts, _stats = self.runner.generate_batch_text([prompt], max_tokens=50, temp=0.85, enable_thinking=False)
            line = _one_line(texts[0] if texts else "", speaker_names(residents.values()))
            if not line or mind.is_echo(line, said):
                break
            said.append(line)
            heard.append(f"{listener['name_zh' if lang == 'zh' else 'name_en']}: {line}")
            out.append(self._emit(listener, line, "reply", f"replies to {speaker['name_en']}"))
            self.db.bump_relationship(listener["id"], speaker["id"], 0.3, note=line[:80])
            speaker, listener = listener, speaker
        if out:  # both sides remember the exchange
            day = out[-1]["sim_day"]
            for me, them in ((opener, partner), (partner, opener)):
                gist = (f"和{them['name_zh']}聊天：“{out[-1]['say'][:80]}”" if lang == "zh"
                        else f"Chatted with {them['name_en']}; it ended on: {out[-1]['say'][:80]}")
                self._remember(me["id"], day, gist, kind="episode", salience=0.55)
        return out

    # ---- gardener whisper
    def whisper(self, res_id: str, message: str, gift: str = "") -> dict:
        from garden_engine import sim_clock
        with self._step_lock:
            res = next((r for r in self.db.list_residents() if r["id"] == res_id), None)
            if res is None:
                raise KeyError(res_id)
            lang = self.db.get_kv("lang", "en")
            tick = int(self.db.get_kv("tick", 0))
            if gift:
                item = self.db.add_item(gift[:60], "A gift from the Gardener.", res["zone_id"], tick=tick)
                self.db.move_item(item, res["zone_id"], res_id)
            said = message or (f"这个给你：{gift}" if lang == "zh" else f"Here, this is for you: {gift}")
            prompt = (f"你是「{res['name_zh']}」。性格：{res['persona_zh']}\n园丁悄悄对你说：“{said}”\n用一句简短的话回答。"
                      if lang == "zh" else
                      f"You are {res['name_en']}. Personality: {res['persona_en']}\n"
                      f"The Gardener whispers to you: \"{said}\"\nReply with ONE short spoken line.")
            texts, _ = self.runner.generate_batch_text([prompt], max_tokens=60, temp=0.8, enable_thinking=False)
            reply = _one_line(texts[0] if texts else "", speaker_names(self.db.list_residents()))
            self.db.add_memory(res_id, sim_clock(tick)[0], f"The Gardener whispered: {said}"[:200],
                               kind="whisper", salience=0.9)
            return self._emit(res, reply, "whisper", f"Gardener: {said}"[:140])

    # ---- resident studio
    def create_resident(self, name: str, persona: str, role: str = "", name_zh: str = "",
                        color: str = "#facc15", zone_id: str = "tea_pavilion", visitor_days: int = 0) -> dict:
        from garden_engine import sim_clock
        with self._step_lock:
            if len(self.db.list_residents()) >= MAX_RESIDENTS:
                raise ValueError(f"Garden is full ({MAX_RESIDENTS} residents)")
            if zone_id not in {z["id"] for z in self.db.list_zones()}:
                raise ValueError("Unknown zone")
            if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
                raise ValueError("color must be #rrggbb")
            rid = "guest_" + uuid.uuid4().hex[:6]
            name, persona = name.strip()[:30], persona.strip()[:300]
            if not name or not persona:
                raise ValueError("name and persona required")
            role = role.strip()[:40] or ("Traveller" if visitor_days else "Newcomer")
            self.db.upsert_resident({
                "id": rid, "name_en": name, "name_zh": name_zh.strip()[:30] or name,
                "role_en": role, "role_zh": role, "color": color, "persona_en": persona, "persona_zh": persona,
                "quirk_en": "Still learning the garden's habits.", "quirk_zh": "还在熟悉花园的规矩。",
                "zone_id": zone_id})
            tick = int(self.db.get_kv("tick", 0))
            day = sim_clock(tick)[0]
            leaves = day + min(14, visitor_days) if visitor_days > 0 else 0
            self.db.execute("UPDATE residents SET is_custom=1, leaves_day=? WHERE id=?", (leaves, rid))
            self.db.add_notice("Gardener", f"{name} has arrived in the garden.", sim_day=day, tick=tick)
            self.version += 1
            return next(r for r in self.db.list_residents() if r["id"] == rid)

    def retire_resident(self, res_id: str, day: int = 0, tick: int = 0):
        """Soft-delete custom residents only; history is kept."""
        res = next((r for r in self.db.list_residents() if r["id"] == res_id), None)
        if res is None:
            raise KeyError(res_id)
        if not res["is_custom"]:
            raise ValueError("The original residents cannot be removed")
        self.db.execute("UPDATE residents SET active=0 WHERE id=?", (res_id,))
        self.db.execute("UPDATE items SET holder_id='' WHERE holder_id=?", (res_id,))
        self.version += 1

    def _expire_visitors(self, day: int, tick: int):
        for r in self.db.list_residents():
            if r["leaves_day"] and day >= r["leaves_day"]:
                self.retire_resident(r["id"])
                self.db.add_item(f"{r['name_en']}'s souvenir", f"Left behind by the visiting {r['role_en']}.",
                                 r["zone_id"], origin="souvenir", tick=tick)
                self.db.add_notice("Gardener", f"{r['name_en']} has moved on. The legend remains.", sim_day=day, tick=tick)
                for other in self.db.list_residents():
                    self.db.add_memory(other["id"], day, f"{r['name_en']} the {r['role_en']} visited and left a souvenir.",
                                       kind="legend", salience=0.8)

    # ---- illustrated chronicle: pin yesterday's picture for the residents to look at
    def _pin_illustrations(self, day: int, hh: int, tick: int):
        queue = self.db.get_kv("easel_queue", [])
        ready = [d for d in queue if d < day and 6 <= hh < 20]
        for d in ready:
            rows = self.db.query("SELECT * FROM chronicles WHERE sim_day=?", (d,))
            path = rows[0]["image_path"] if rows else ""
            if not path or not os.path.isfile(path):
                continue
            for it in self.db.list_items():
                if it["image_path"] == path:  # redrawn: replace the old pin
                    self.db.delete_item(it["id"])
                    self.db.execute("DELETE FROM item_votes WHERE item_id=?", (it["id"],))
            self.db.add_item(f"Chronicle Illustration, Day {d}",
                             f"How Day {d} was drawn: {rows[0]['headline']}"[:200],
                             GALLERY_ZONE, origin="chronicle", image_path=path, tick=tick)
            self.db.add_notice("Gallery Club", f"Day {d} has been painted! Come see how you were drawn at the gallery_easel.",
                               sim_day=day, tick=tick)
        if ready:
            self.db.set_kv("easel_queue", [d for d in self.db.get_kv("easel_queue", []) if d not in ready])

    # ---- gallery easel
    def _gallery_vote(self, item: dict, res: dict, action: str, say: str, day: int, tick: int):
        if item["zone_id"] != GALLERY_ZONE:
            return
        vote = "archive" if re.search(r"archive|keep|收藏|存档", action, re.I) else "leave"
        self.db.execute("INSERT OR REPLACE INTO item_votes VALUES(?,?,?,?)", (item["id"], res["id"], vote, say[:220]))
        votes = self.db.query("SELECT vote FROM item_votes WHERE item_id=?", (item["id"],))
        yes = sum(v["vote"] == "archive" for v in votes)
        if len(votes) >= VOTE_QUORUM and yes * 2 > len(votes):
            self.db.move_item(item["id"], "book_hut", "")
            self.db.add_notice("Gallery Club", f"'{item['name']}' was voted into the Old Book Cabin ({yes}/{len(votes)}).",
                               sim_day=day, tick=tick)

    # ---- vision: looking around + sky mirror
    def _periodic_vision(self, tick: int, phase: str, weather: str, cat_zone: str, data_dir: str):
        look = int(os.environ.get("ZEN_SNAPSHOT_EVERY", "0"))
        sky = int(os.environ.get("ZEN_SKY_EVERY", "18"))
        url = os.environ.get("SKY_CAM_URL", "")
        residents = self.db.list_residents()
        if not residents:
            return
        res = residents[tick % len(residents)]
        try:
            if look > 0 and tick % look == 0:
                zone = next(z for z in self.db.list_zones() if z["id"] == res["zone_id"])
                path = os.path.join(data_dir, "look.png")
                render_zone(path, zone, [p for p in residents if p["zone_id"] == zone["id"]],
                            weather, phase, cat_zone == zone["id"], seed=tick)
                txt, _ = self.runner.generate_vision(
                    f"You are {res['name_en']} looking around. Say in ONE short sentence what you notice.",
                    path, max_tokens=60)
                if _one_line(txt):
                    self._emit(res, "", "look_around", "looks around", thought=_one_line(txt), vision=True)
            if url and sky > 0 and tick % sky == 0:
                from PIL import Image
                with urllib.request.urlopen(url, timeout=5) as r:
                    im = Image.open(io.BytesIO(r.read(10 * 1024 * 1024))).convert("RGB")
                im.thumbnail((512, 512))
                path = os.path.join(data_dir, "sky.png")
                im.save(path, "PNG")
                txt, _ = self.runner.generate_vision("Describe the sky or light in this picture in ONE short sentence.",
                                                     path, max_tokens=50)
                if _one_line(txt):
                    self.db.set_kv("sky_note", {"text": _one_line(txt), "tick": tick})
        except Exception as e:  # optional hooks must never stop the world
            print(f"[zen-garden] periodic vision skipped: {e}", flush=True)
