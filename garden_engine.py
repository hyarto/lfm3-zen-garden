"""
Zen Garden Simulation Engine — powered by LFM3-VL-2B MLX on M4 MacBook Air.
Features:
- 7 stateful zones with real physics (zen sand raked/footprinted/rain-washed, tea pot, koi fish,
  bamboo wind chime, wooden noticeboard, wandering calico cat Mochi, dropped items & photos).
- 6 sharply contrasting residents with private THOUGHT, optional SILENT speech, real actions,
  persistent SQLite memories, evolving relationships, and nightly dream reflections.
- True B=6 batched Metal inference (~1.5s/tick) + Vision reaction when Gardener drops an image!
- Supports both English ('en', default — sharpest & pairs with .15 TTS) and Chinese ('zh').
"""
import os
import random
import re
import threading
import time
import urllib.request
from typing import Optional

import agent_mind as mind
import cluster
import intervention
import loop_score
import maps
import work
import world_rules
from goals import GoalMixin
from engine_social import GALLERY_ZONE, SocialMixin, is_silence, speaker_names, strip_speaker
from residents import RosterMixin
from ecology import EcologyMixin, craft_intent
from garden_db import GardenDB
from mysteries import MysteryMixin
from props import PropsMixin
from work import JOBS, WorkMixin

ZONES_SEED = [
    {
        "id": "sand_court",
        "name_en": "Zen Sand Court",
        "name_zh": "枯山水砂庭",
        "x": 0.25, "y": 0.30,
        "desc_en": "Raked white gravel with three mossy boulders.",
        "desc_zh": "白砂耙纹与三块青苔庭石。",
        "state": {"sand": "pristine_ripples", "raked_by": "Shizhou"},
    },
    {
        "id": "koi_pond",
        "name_en": "Koi Pond & Bridge",
        "name_zh": "石桥锦鲤池",
        "x": 0.62, "y": 0.28,
        "desc_en": "Arched stone bridge over dark green water with 7 orange-and-white koi.",
        "desc_zh": "小石桥横跨碧水，池里游着七尾锦鲤。",
        "state": {"koi_count": 7, "koi_fed": False, "ripples": "gentle"},
    },
    {
        "id": "tea_pavilion",
        "name_en": "Pine-Wind Tea Pavilion",
        "name_zh": "松风茶亭",
        "x": 0.45, "y": 0.56,
        "desc_en": "Open cedar pavilion with a cast-iron kettle and clay cups.",
        "desc_zh": "松木敞亭，泥炉铁壶与几个粗陶茶杯。",
        "state": {"tea_pot": "warm_oolong", "brewed_by": "Chamian", "cups": 3},
    },
    {
        "id": "bamboo_path",
        "name_en": "Bamboo Grove Path",
        "name_zh": "竹林小径",
        "x": 0.80, "y": 0.58,
        "desc_en": "Tall green stalks with a brass wind chime hanging from a crooked branch.",
        "desc_zh": "修竹夹道，斜枝上悬着一串铜风铃。",
        "state": {"chime": "gentle", "fallen_leaves": "light"},
    },
    {
        "id": "book_hut",
        "name_en": "Old Book Cabin",
        "name_zh": "旧书木屋",
        "x": 0.18, "y": 0.72,
        "desc_en": "Small cedar hut smelling of cedar smoke, ink, and old almanacs.",
        "desc_zh": "旧木屋里堆满线装杂书、残墨与一盏纸灯笼。",
        "state": {"lantern": "off", "open_book": "Almanac of Cloud Shapes"},
    },
    {
        "id": "rain_veranda",
        "name_en": "Rain-Watching Veranda",
        "name_zh": "观雨廊",
        "x": 0.65, "y": 0.80,
        "desc_en": "Deep wooden eaves with cushions and two oiled-paper umbrellas.",
        "desc_zh": "深檐木廊，放着蒲团与两把油纸伞。",
        "state": {"umbrellas": 2, "cushion_warm": False},
    },
    {
        "id": "noticeboard",
        "name_en": "Wooden Noticeboard",
        "name_zh": "木牌告示栏",
        "x": 0.44, "y": 0.18,
        "desc_en": "Weathered cedar post pinned with scraps of paper, reminders, and odd poems.",
        "desc_zh": "风吹日晒的木牌，钉着居民们留下的纸条与怪诗。",
        "state": {"pins": 1},
    },
    {
        "id": "gallery_easel",
        "name_en": "Outdoor Gallery Easel",
        "name_zh": "露天画架",
        "x": 0.84, "y": 0.18,
        "desc_en": "A weathered easel where pictures are pinned up for critique.",
        "desc_zh": "一座风化的画架，钉上画片供大家品评。",
        "state": {"exhibit": "empty"},
    },
] + maps.EXTRA_ZONES

RESIDENTS_SEED = [
    {
        "id": "shizhou",
        "name_en": "Shizhou", "name_zh": "石舟",
        "role_en": "Sand-Raker", "role_zh": "耙沙匠",
        "color": "#d97706",
        "persona_en": "Dry, meticulous craftsman who takes immense pride in his raked gravel lines. Gets quietly grumpy if someone steps on his patterns or if rain ruins them, yet secretly enjoys compliments.",
        "persona_zh": "嘴硬心细的耙沙匠，对枯山水沙纹有轻微强迫症。别人踩花或下雨冲毁沙纹会暗暗生闷气，但被人夸一句能暗爽半天。",
        "quirk_en": "Judges people by how carefully they walk around gravel; mutters about geometry.",
        "quirk_zh": "看人先看走路轻不轻，嘴上爱嘀咕线条与对称。",
        "zone_id": "sand_court",
    },
    {
        "id": "chamian",
        "name_en": "Chamian", "name_zh": "茶眠",
        "role_en": "Drowsy Tea-Brewer", "role_zh": "瞌睡茶师",
        "color": "#10b981",
        "persona_en": "Half-asleep, warm-hearted tea experimenter who brews eccentric infusions (roasted pine needles, toasted rice, tangerine peel). Perpetually misplaces her wooden ladle and loves harmless gossip.",
        "persona_zh": "总像没睡醒的暖心茶师，爱拿松针、炒米、陈皮乱泡怪茶，天天找不着自己的木勺，醒神后特别爱听八卦。",
        "quirk_en": "Offers odd homemade tea to solve every problem; yawns mid-thought.",
        "quirk_zh": "遇到任何事第一反应都是先泡一壶怪茶压压惊。",
        "zone_id": "tea_pavilion",
    },
    {
        "id": "shuyu",
        "name_en": "Shuyu", "name_zh": "数鱼",
        "role_en": "Koi-Counter", "role_zh": "数鱼人",
        "color": "#38bdf8",
        "persona_en": "Spacey, deadpan daydreamer obsessed with counting the pond's koi. There are 7 koi, yet Shuyu calmly insists there are 9 (counting shadows or an 'invisible ninth fish').",
        "persona_zh": "一本正经爱走神的观鱼人。池塘明明只有七条锦鲤，却淡定坚持说数出了九条（把倒影和传说中的第九条也算上了）。",
        "quirk_en": "Turns mundane garden happenings into gently surreal riddles or counts.",
        "quirk_zh": "说话自带轻微冷幽默和莫名其妙的数字执念。",
        "zone_id": "koi_pond",
    },
    {
        "id": "moqian",
        "name_en": "Moqian", "name_zh": "墨签",
        "role_en": "Noticeboard Chronicler", "role_zh": "木牌记事者",
        "color": "#a78bfa",
        "persona_en": "Witty, slightly dramatic hermit who prefers leaving terse, gossipy 1-line notes or wry haikus on the wooden noticeboard rather than chatting face-to-face.",
        "persona_zh": "带点冷吐槽气质的书呆子，不太爱当面寒暄，但最喜欢在木牌告示栏贴一针见血的小纸条或略带戏剧性的短句。",
        "quirk_en": "Treats tiny garden incidents like grand historical chronicles.",
        "quirk_zh": "总把丢勺子、猫打喷嚏这类芝麻小事写成史诗级大事记。",
        "zone_id": "book_hut",
    },
    {
        "id": "fengling",
        "name_en": "Fengling", "name_zh": "风铃",
        "role_en": "Wandering Tinkerer", "role_zh": "修铃闲人",
        "color": "#f472b6",
        "persona_en": "Restless, enthusiastic tinkerer who fixes wind chimes, collects shiny pebbles, and rushes to inspect anything strange the Gardener drops. Sometimes clumsily steps on Shizhou's raked sand.",
        "persona_zh": "闲不住的好奇宝宝兼手工匠，热衷修风铃、捡亮石子，园丁一空投怪东西准第一个冲过去围观，偶尔会不小心踩花石舟的沙纹。",
        "quirk_en": "Pokes unfamiliar objects first and asks questions later.",
        "quirk_zh": "看到没见过的物件总想先敲一敲、拆一拆研究构造。",
        "zone_id": "bamboo_path",
    },
    {
        "id": "xingchi",
        "name_en": "Xingchi", "name_zh": "星迟",
        "role_en": "Nocturnal Stargazer", "role_zh": "迟眠观星者",
        "color": "#60a5fa",
        "persona_en": "Grumpy before noon, razor-sharp at dusk and midnight. Best friends with Mochi the wandering calico cat, and notices subtle clues or hidden drama everyone else overlooks.",
        "persona_zh": "中午前永远有起床气，傍晚到深夜精神抖擞。和流浪三花猫「年糕」关系最铁，总能发现别人漏掉的诡异细节。",
        "quirk_en": "Complains about bright sunlight; treats the stray cat as an equal advisor.",
        "quirk_zh": "讨厌刺眼的上午太阳，总把三花猫当成高人请教意见。",
        "zone_id": "rain_veranda",
    },
]

WEATHERS = ["clear", "breeze", "mist", "sunshower", "rain", "starry"]
WEATHER_ZH = {
    "clear": "晴朗", "breeze": "微风", "mist": "薄雾",
    "sunshower": "太阳雨", "rain": "细雨", "starry": "星夜",
}
SPEED_INTERVALS = {
    "paused": None,
    "zen": 25.0,       # calm meditative pace (~25s/tick)
    "brisk": 6.0,      # lively observation (~6s/tick)
    "timelapse": 0.4,  # max M4 throughput (~2s/tick wall = 1 simulated day in ~2.5 min!)
}


def sim_clock(tick: int) -> tuple[int, int, int, str, str]:
    """Each tick = 20 simulated minutes starting at Day 1 06:00."""
    total_mins = 6 * 60 + tick * 20
    day = 1 + (total_mins // 1440)
    day_mins = total_mins % 1440
    hh, mm = day_mins // 60, day_mins % 60
    t_str = f"{hh:02d}:{mm:02d}"
    if 5 <= hh < 8:
        phase = "dawn"
    elif 8 <= hh < 12:
        phase = "morning"
    elif 12 <= hh < 17:
        phase = "afternoon"
    elif 17 <= hh < 20:
        phase = "dusk"
    else:
        phase = "night"
    return day, hh, mm, t_str, phase


def _clean_line(s: str) -> str:
    s = (s or "").strip()
    s = re.sub(r'^["\'`“”<>]+|["\'`“”<>]+$', "", s).strip()
    return s


# Word-bounded so "locate" is not "cat", "carpet" is not "pet", "raindrops" is not "drop".
ACTION_PATTERNS = {
    "rake": r"\brak(?:e|es|ed|ing)\b|耙沙|沙纹",
    "brew": r"\bbrew(?:s|ed|ing)?\b|泡茶|煮茶",
    "drink": r"\b(?:drink|sip)(?:s|ped|ping|ing)?\b|喝茶",
    "koi": r"\b(?:feed(?:s|ing)?|koi)\b|喂鱼|数鱼",
    "chime": r"\b(?:repair(?:s|ed|ing)?|chimes?)\b|风铃",
    "cat": r"\b(?:pet(?:s|ted|ting)?|cat|mochi)\b|猫",
    "pick_up": r"\bpick(?:s|ed|ing)?[ _]up\b|捡(?!石子)|拿起",
    "drop": r"\b(?:drop(?:s|ped|ping)?(?! by| in\b)|(?:place[sd]?|placing)(?= (?:the|a|an|my|it|this|that|down)\b)"
            r"|put(?:s|ting)? down)\b|放下",
}


VERB_FIRST = re.compile(r"\s*(pick[ _]?up|drop|捡(?!石子)起?|拿起|放下)")


def action_is(kind: str, text: str) -> bool:
    # "_" is a regex word char: without this, the ids we offer in the prompt (rake_sand, ...) never match
    return re.search(ACTION_PATTERNS[kind], text.replace("_", " "), re.I) is not None


# "walk_to_tea_pavilion", "head back to the koi pond", "去松风茶亭": a move written in the wrong slot
_GO_EN = re.compile(r"^\s*(?:(?:walk|go|head|wander|move|stroll|return|drift)(?:s|es|ing)?(?: (?:over|back))?"
                    r"(?: (?:to|toward|towards|into))?|visit(?:s|ing)?) +(?:the )?(.+)$", re.I)
_GO_ZH = re.compile(r"^\s*(?:走到|走向|走去|回到|移步|前往|去)\s*(.+)$")


def move_target(action: str, valid_zones: set[str]) -> Optional[str]:
    """The zone an ACTION is really asking to walk to, if any. Only a leading movement verb counts."""
    text = (action or "").replace("_", " ").strip(" .。!！")
    m = _GO_EN.match(text) or _GO_ZH.match(text)
    dest = (m.group(1) if m else text).lower().strip()
    for z in ZONES_SEED:
        if z["id"] not in valid_zones:
            continue
        names = [z["id"].replace("_", " "), z["name_en"].lower(), z["name_zh"]]
        if dest in names or (m and any(dest.startswith(n) for n in names)):
            return z["id"]
    return None


# a small model also answers in markdown, or puts all four fields on one line
_DECOR = re.compile(r"^[\s>#*\-•]+|\*\*|__(?=\W|$)")
_INLINE_FIELD = re.compile(r"(?<=\S)[ \t]+(?=(?:MOVE|ACTION|SAY)\s*[:：])")
_FIELD = r"^(?:{})\s*[:：]\s*(.*)$"


def _zone_in(text: str, valid_zones: set[str]) -> Optional[str]:
    """The first zone a MOVE value mentions, by id or by either name. "stay ..." means stay."""
    t = text.lower().replace("_", " ").strip()
    if t.startswith(("stay", "留", "不动", "原地")):
        return None
    hits = []
    for z in ZONES_SEED:
        if z["id"] in valid_zones:
            names = (z["id"].replace("_", " "), z["name_en"].lower(), z["name_zh"])
            hits += [(t.find(n), z["id"]) for n in names if n in t]
    return min(hits)[1] if hits else None


def parse_resident_reply(raw: str, valid_zones: set[str], cur_zone: str) -> dict:
    thought = first = action = say = ""
    move = None
    raw = raw or ""
    if "<think>" in raw and "</think>" not in raw:  # cut off while still reasoning: nothing usable
        raw = ""
    raw = raw.split("</think>", 1)[-1]
    for line in raw.splitlines():
        line = _DECOR.sub("", line).strip()
        for part in _INLINE_FIELD.split(line):
            if not part:
                continue
            if m := re.match(_FIELD.format("THOUGHT|内心独白|想法"), part, re.I):
                thought = thought or _clean_line(m.group(1))
            elif m := re.match(_FIELD.format("MOVE|移动|去向"), part, re.I):
                move = _zone_in(_clean_line(m.group(1)), valid_zones) or move
            elif m := re.match(_FIELD.format("ACTION|动作|行动"), part, re.I):
                # "pick_up:<Wooden Tea Ladle>": the menu's brackets copied around a real value
                action = _clean_line(re.sub(r"[<>＜＞]", "", m.group(1))) or action
            elif m := re.match(_FIELD.format("SAY|发言|说话"), part, re.I):
                say = _clean_line(m.group(1))
                say = "" if is_silence(say) else say
            else:
                first = first or _clean_line(part)

    thought = thought or first[:140]
    target_zone = move or move_target(action, valid_zones) or cur_zone  # 2B: MOVE: stay + walk_to_<zone>
    return {
        "thought": thought[:220],
        "target_zone": target_zone,
        "action": (action or "idle")[:140],
        "say": say[:220],
    }


# menu templates a small model sometimes copies verbatim: "pin_note:<贴纸条>"
_PLACEHOLDERS = {"short note", "short 1-line note", "一句短纸条", "一句纸条", "贴纸条",
                 "name of a new garden ritual", "新仪式名"}


def filled_in(text: str) -> str:
    """What the model put into a <...> slot, or "" when it just copied the slot."""
    text = (text or "").strip(" <>＜＞")
    return "" if text.lower() in _PLACEHOLDERS else text


def parse_chronicle(raw: str) -> dict[str, list[str]]:
    """Lines under each of HEADLINE / SUMMARY / POEM. Real models put the poem on the lines below its label."""
    parts, key = {"HEADLINE": [], "SUMMARY": [], "POEM": []}, None
    for line in (raw or "").splitlines():
        line = _DECOR.sub("", line).strip()
        if m := re.match(r"^(HEADLINE|SUMMARY|POEM)\s*[:：]\s*(.*)$", line, re.I):
            key, line = m.group(1).upper(), m.group(2)
        if key and (text := _clean_line(line).strip(" /")):
            parts[key].append(text)
    return parts


VISION_TRIES = 3
LOAD_RETRY_S = 30.0


class GardenEngine(GoalMixin, RosterMixin, SocialMixin, MysteryMixin, EcologyMixin, WorkMixin, PropsMixin):
    def __init__(self, db: GardenDB, runner, tts_url: str = "http://192.168.124.15:18090"):
        self.db = db
        self.runner = runner
        self.tts_url = tts_url.rstrip("/")
        self._step_lock = threading.Lock()
        self._stop_ev = threading.Event()
        self._wake_ev = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self.last_tick_stats = {"wall_s": 0.0, "tps": 0.0, "vision_calls": 0}
        self._bootstrap_if_empty()
        self.rng = random.Random()
        self.version = 0  # bumped on every visible change (drives SSE)
        self._props_lock = threading.Lock()
        self.illustrator = None  # set by the server (optional LAN image model)
        self.barometer = None  # set by the server (optional homelab telemetry)
        self.thinking = os.environ.get("ZEN_THINKING", "0") == "1"
        for z in ZONES_SEED:  # add zones introduced after a DB was first seeded
            if z["id"] not in {x["id"] for x in self.db.list_zones()}:
                self.db.upsert_zone(z)

    def _bootstrap_if_empty(self):
        if self.db.count_residents() == 0:
            for z in ZONES_SEED:
                self.db.upsert_zone(z)
            for r in RESIDENTS_SEED:
                self.db.upsert_resident(r)
            self.db.set_kv("tick", 0)
            self.db.set_kv("weather", "breeze")
            self.db.set_kv("cat_zone", "rain_veranda")
            self.db.set_kv("lang", "en")
            self.db.set_kv("speed", "zen")
            self.db.set_kv("bell_tick", -100)
            self.db.add_notice(
                "Gardener",
                "Welcome to the Zen Garden. The kettle is warm, the sand is fresh, and Mochi the calico cat is napping on the veranda.",
                sim_day=1, tick=0,
            )
            self.db.add_item(
                "Wooden Tea Ladle",
                "Chamian's favorite bamboo ladle, somehow left leaning against the stone bridge.",
                zone_id="koi_pond",
                origin="garden",
                tick=0,
            )

    def start_background(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop_ev.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop_background(self):
        self._stop_ev.set()
        self._wake_ev.set()

    def set_speed(self, speed: str):
        self.version += 1
        if speed not in SPEED_INTERVALS:
            raise ValueError(f"Invalid speed: {speed}")
        self.db.set_kv("speed", speed)
        self._wake_ev.set()

    def set_lang(self, lang: str):
        self.version += 1
        if lang not in ("en", "zh"):
            raise ValueError("lang must be 'en' or 'zh'")
        self.db.set_kv("lang", lang)

    def set_weather(self, weather: str):
        self.version += 1
        if weather not in WEATHERS:
            raise ValueError(f"Invalid weather: {weather}")
        self.db.set_kv("weather", weather)
        if weather in ("rain", "sunshower"):
            self._apply_rain_to_sand()

    def _apply_rain_to_sand(self):
        zones = {z["id"]: z for z in self.db.list_zones()}
        sc = zones.get("sand_court")
        if sc and sc["state"].get("sand") != "rain_washed":
            st = dict(sc["state"])
            st["sand"] = "rain_washed"
            self.db.update_zone_state("sand_court", st)

    def ring_bell(self, message: str = ""):
        self.version += 1
        tick = int(self.db.get_kv("tick", 0))
        day, _, _, t_str, _ = sim_clock(tick)
        self.db.set_kv("bell_tick", tick)
        note = message.strip() or "A deep bronze bell rings across the garden."
        self.db.add_notice("Temple Bell", note, sim_day=day, tick=tick)

    def _loop(self):
        # Preload LFM3-VL-2B in background so server starts immediately
        while not self._stop_ev.is_set():  # giving up would freeze the garden until a restart
            try:
                self.runner.load_model()
                break
            except Exception as e:
                print(f"[zen-garden] model load err (will retry): {e}", flush=True)
                self._stop_ev.wait(LOAD_RETRY_S)
        while not self._stop_ev.is_set():
            speed = self.db.get_kv("speed", "zen")
            interval = SPEED_INTERVALS.get(speed)
            if interval is None:
                self._wake_ev.wait(timeout=1.5)
                self._wake_ev.clear()
                continue
            try:
                self.step_once()
            except Exception as e:
                print(f"[zen-garden] step_once err: {e}", flush=True)
                time.sleep(2.0)
            self._wake_ev.wait(timeout=interval)
            self._wake_ev.clear()

    def _maybe_evolve_environment(self, tick: int, phase: str) -> tuple[str, str]:
        weather = self.db.get_kv("weather", "breeze")
        # Natural weather drift every ~6 ticks
        if tick > 0 and tick % 6 == 0 and random.random() < 0.45:
            if phase == "night":
                weather = random.choice(["starry", "starry", "mist", "rain", "breeze"])
            elif phase == "dawn":
                weather = random.choice(["mist", "clear", "breeze", "sunshower"])
            else:
                weather = random.choice(["clear", "breeze", "breeze", "sunshower", "rain", "mist"])
            self.db.set_kv("weather", weather)
        if weather in ("rain", "sunshower"):
            self._apply_rain_to_sand()

        # Stray calico cat Mochi wanders every ~3 ticks
        cat_zone = self.db.get_kv("cat_zone", "rain_veranda")
        if tick > 0 and tick % 3 == 0 and random.random() < 0.55:
            if weather in ("rain", "sunshower"):
                cat_zone = random.choice(["rain_veranda", "tea_pavilion", "book_hut"])
            else:
                cat_zone = random.choice([z["id"] for z in ZONES_SEED if maps.map_of(z["id"]) == "garden"])
            self.db.set_kv("cat_zone", cat_zone)

        # Tea cools down over time; koi get hungry at dawn & afternoon; wind chime tangles in rain
        zones = {z["id"]: z for z in self.db.list_zones()}
        tp = zones.get("tea_pavilion")
        if tp and tick % 9 == 0 and tp["state"].get("tea_pot") not in ("empty", "cold"):
            st = dict(tp["state"])
            st["tea_pot"] = "cold"
            self.db.update_zone_state("tea_pavilion", st)
        kp = zones.get("koi_pond")
        if kp and tick % 18 == 0 and kp["state"].get("koi_fed"):
            st = dict(kp["state"])
            st["koi_fed"] = False
            self.db.update_zone_state("koi_pond", st)
        bp = zones.get("bamboo_path")
        if bp and weather in ("rain", "breeze") and tick % 11 == 0 and random.random() < 0.35:
            st = dict(bp["state"])
            st["chime"] = "tangled"
            self.db.update_zone_state("bamboo_path", st)
        bh = zones.get("book_hut")
        if bh:
            want_lantern = "lit" if phase in ("dusk", "night", "dawn") else "off"
            if bh["state"].get("lantern") != want_lantern:
                st = dict(bh["state"])
                st["lantern"] = want_lantern
                self.db.update_zone_state("book_hut", st)

        return weather, cat_zone

    def _apply_cluster(self, tick: int, phase: str, weather: str) -> str:
        """Change the sky only when the cluster's mood changes, so the Gardener stays in charge."""
        if not self.barometer or not self.barometer.enabled():
            return weather
        self.barometer.maybe_poll()
        mood = cluster.mood_of(self.barometer.metrics, phase)
        if mood == self.db.get_kv("cluster_mood", "calm"):
            return weather
        self.db.set_kv("cluster_mood", mood)
        if mood == "calm":
            return weather
        en, zh = cluster.EVENTS[mood]
        self.db.set_kv("micro_event", {"en": en, "zh": zh, "zone_id": "", "tick": tick})
        weather = cluster.WEATHER[mood]
        self.db.set_kv("weather", weather)
        if weather == "rain":
            self._apply_rain_to_sand()
        return weather

    def set_cluster_sync(self, enabled: bool):
        self.db.set_kv("cluster_sync", bool(enabled))
        self.db.set_kv("cluster_mood", "calm")
        if enabled and self.barometer:
            self.barometer.maybe_poll(force=True)
        self.version += 1

    def _build_resident_prompt(
        self,
        res: dict,
        zones_map: dict[str, dict],
        residents: list[dict],
        items: list[dict],
        notices: list[dict],
        recent_zone_events: list[dict],
        memories: list[dict],
        rels: list[dict],
        day: int,
        t_str: str,
        phase: str,
        weather: str,
        cat_zone: str,
        lang: str,
        bell_recent: bool,
        vision_item: Optional[dict] = None,
        iv: Optional[dict] = None,
    ) -> str:
        cur_z = zones_map[res["zone_id"]]
        is_zh = lang == "zh"
        iv = iv or {"level": 0, "hot": set(), "action": ""}
        hot = iv["hot"]
        # a looped topic is not shown back to the resident: not in notices, memories, chat or neighbours' lines
        notices = [n for n in notices if not intervention.mentions(n["content"], hot)]
        memories = [m for m in memories if not intervention.mentions(m["content"], hot)]
        recent_zone_events = [e for e in recent_zone_events
                              if not intervention.mentions(e["say"] or e["action_detail"], hot)]
        if hot:
            residents = [{**r, "last_say": "" if intervention.mentions(r.get("last_say", ""), hot) else r.get("last_say", ""),
                          "last_action": "" if intervention.mentions(r.get("last_action", ""), hot) else r.get("last_action", "")}
                         for r in residents]
        persona = intervention.persona(res, is_zh, int(self.db.get_kv("tick", 0)), hot)
        z_name = cur_z["name_zh"] if is_zh else cur_z["name_en"]
        others_here = [r for r in residents if r["zone_id"] == res["zone_id"] and r["id"] != res["id"]]
        others_str = (
            ", ".join(
                f"{r['name_zh'] if is_zh else r['name_en']} ({r['last_action'] or 'nearby'}"
                + (f', just said: "{r["last_say"]}"' if r.get("last_say") else "")
                + ")"
                for r in others_here
            )
            if others_here
            else ("无他人" if is_zh else "nobody else here")
        )
        zone_items = [it for it in items if it["zone_id"] == res["zone_id"] and not it["holder_id"]]
        items_str = (
            "; ".join(f"{it['name']} ({it['description']})" for it in zone_items[:4])
            if zone_items
            else ("无特殊物件" if is_zh else "none")
        )
        carrying = [it for it in items if it["holder_id"] == res["id"]]
        carry_str = ", ".join(it["name"] for it in carrying) if carrying else ("空手" if is_zh else "nothing")

        cat_here = cat_zone == res["zone_id"]
        notice_str = "; ".join(f"[{n['author']}] {n['content']}" for n in notices[:3]) or "empty"
        mem_str = " | ".join(m["content"] for m in memories[:3]) or ("暂时想不起什么" if is_zh else "nothing comes to mind")
        names = {r["id"]: r["name_zh" if is_zh else "name_en"] for r in residents}
        known = [rl for rl in rels if rl["res_b"] in names]
        # strongest feelings first (dislikes matter as much as friendships), neighbours before others
        near = {r["id"] for r in others_here}
        known.sort(key=lambda rl: (rl["res_b"] not in near, -abs(rl["affinity"])))
        rel_str = ", ".join(
            f"{names[rl['res_b']]}{'：' if is_zh else ' = '}{mind.feeling(rl['affinity'], is_zh)}" for rl in known[:4]
        ) or ("暂无" if is_zh else "neutral")
        recent_chat = " | ".join(
            f"{e['resident_name']}: {e['say'] or e['action_detail']}"
            for e in recent_zone_events[:3]
            if e["resident_id"] != res["id"]
        ) or ("很安静" if is_zh else "quiet")

        # Summarize other zones briefly so resident knows where to wander
        job = JOBS.get(res["id"])
        goal = self.active_goal(res["id"])
        extra_zones = ((job["zone"],) if job else ()) + ((self._goal_zone(goal),) if goal else ())
        nearby = maps.offered_zones(list(zones_map.values()), res["zone_id"], extra_zones)
        zone_list_str = ", ".join(
            f"{z['id']}({z['name_zh'] if is_zh else z['name_en']})" for z in nearby
        )
        z_state_str = ", ".join(f"{k}={v}" for k, v in cur_z["state"].items())
        _za_map = {
            "sand_court": ("rake_sand, admire_stones, daydream", "rake_sand(耙沙), 赏石, 发呆"),
            "koi_pond": ("feed_koi, count_koi, watch_ripples", "feed_koi(喂鱼), 数鱼, 观水"),
            "tea_pavilion": ("brew_tea, drink_tea, chat", "brew_tea(泡茶), drink_tea(喝茶), 闲聊"),
            "bamboo_path": ("repair_chime, listen_wind, collect_pebble", "repair_chime(修风铃), 听竹风, 捡石子"),
            "book_hut": ("read, write_journal, trim_lantern", "read(看旧书), 写日记, 拨灯笼"),
            "rain_veranda": ("watch_sky, nap, stretch", "观云/观雨, 打盹, 伸懒腰"),
            "noticeboard": ("pin_note:<short 1-line note>, read_notes", "pin_note:<一句短纸条>, 读告示"),
            "gallery_easel": ("study_picture, critique, sketch", "看画, 评画, 写生"),
        }
        _za_map.update(maps.ZONE_ACTIONS)
        za_en, za_zh = _za_map.get(cur_z["id"], ("observe, daydream", "观察, 发呆"))
        actions = list(zip(za_en.split(", "), za_zh.split(", ")))
        if cat_here:
            actions.append(("pet_cat", "pet_cat(撸猫)"))
        actions += self._craft_offers(res, cur_z, items)
        if zone_items:
            actions += [("pick_up:<item>", "pick_up:<物件>"), ("inspect", "inspect(细看)")]
        if carrying:
            actions.append(("drop:<item>", "drop:<物件>"))
        actions.append(("pin_note:<short note>", "pin_note:<贴纸条>"))
        needs = self.needs_for(res["id"])
        own = self.db.list_events(limit=30, resident_id=res["id"])
        recent_keys = {loop_score.action_key(e) for e in loop_score.own_turns(own)[:world_rules.HABIT_WINDOW]}
        actions = world_rules.offer(actions, needs, cur_z["state"], recent_keys, self.rng)
        if iv["level"] >= 2:  # the worn-out action leaves the menu (unless the world really needs it)
            actions = [a for a in actions if world_rules.offered_key(a[0]) != iv["action"]
                       or world_rules.needs_world_repair(iv["action"], cur_z["state"])] or [("wander", "出去走走")]
        if cur_z["id"] in ("tea_pavilion", "rain_veranda", "noticeboard") and self.rng.random() < 0.12:
            actions.append(("start_ritual:<name of a new garden ritual>", "start_ritual:<新仪式名>"))
        offers, replace = self._work_offers(res, day, int(t_str[:2]))
        actions = offers if replace else offers + self._goal_offer(res, cur_z["id"], actions)
        zone_actions_en = ", ".join(a[0] for a in actions)
        zone_actions_zh = ", ".join(a[1] for a in actions)
        visited = {e["zone_id"] for e in own[:12]} | {cur_z["id"]}
        here = {z["id"] for z in nearby}
        fresh = sorted(here - visited) or sorted(here - {cur_z["id"]})
        need_lines = world_rules.hints(needs, cur_z["id"], self.rng.choice(fresh), is_zh, cur_z["state"])
        need_str = ("\n" + ("；" if is_zh else ". ").join(need_lines)) if need_lines else ""

        show_quirk = bool(res["quirk_zh" if is_zh else "quirk_en"]) and self.rng.random() < mind.QUIRK_CHANCE and not intervention.mentions(res["quirk_zh" if is_zh else "quirk_en"], hot)
        if is_zh:
            vision_hint = (
                f"\n你眼前正放着园丁留下的图片物件「{vision_item['name']}」，请结合你看到的真实画面做出反应！"
                if vision_item
                else ""
            )
            return (
                f"你是禅定花园里的居民「{res['name_zh']}」（{res['role_zh']}）。\n"
                f"性格：{persona}\n" + (f"小怪癖：{res['quirk_zh']}\n" if show_quirk else "")
                + f"时间：第{day}天 {t_str}（{phase}），天气：{WEATHER_ZH.get(weather, weather)}"
                + ("，刚才庭院铜钟响了一声。" if bell_recent else "。")
                + f"\n当前位置：{z_name}（{cur_z['id']}），状态：{z_state_str}"
                + ("；三花猫「年糕」正趴在这里。" if cat_here else "")
                + f"\n同区域的人：{others_str}\n地上物件：{items_str}\n手里拿着：{carry_str}"
                + f"\n最近动态：{recent_chat}\n告示栏最新：{notice_str}\n你的记忆：{mem_str}\n人际印象：{rel_str}"
                + f"\n可选区域：{zone_list_str}{need_str}{vision_hint}\n"
                "规则：保持鲜明个性与小执念，禁止说“真宁静/好平和/微风拂过”这类空洞套话！如果周围没人或不想聊天，SAY 填 SILENT。\n"
                f"当前可用动作：{zone_actions_zh}。好奇的话可以换去别的区域串门！\n"
                "请严格只输出以下 4 行中文：\n"
                "THOUGHT: <一句只有自己听见的私下嘀咕>\n"
                "MOVE: <stay 或 区域id>\n"
                "ACTION: <一个具体动作>\n"
                "SAY: <一句自然简短的话，或 SILENT>"
            )

        vision_hint = (
            f"\nRIGHT IN FRONT OF YOU is an image dropped by the Gardener ('{vision_item['name']}'). Look closely at what is actually in the picture and react in character!"
            if vision_item
            else ""
        )
        return (
            f"You are {res['name_en']} ({res['role_en']}) living in a tiny Zen Garden.\n"
            f"Personality: {persona}\n" + (f"Quirk: {res['quirk_en']}\n" if show_quirk else "")
            + f"Time: Day {day}, {t_str} ({phase}) | Weather: {weather}"
            + (" | A deep temple bell just rang!" if bell_recent else "")
            + f"\nCurrent Zone: {z_name} [{cur_z['id']}] | State: {z_state_str}"
            + (" | Mochi the calico cat is curled up right here!" if cat_here else "")
            + f"\nPeople here: {others_str}\nObjects on ground: {items_str}\nCarrying: {carry_str}"
            + f"\nRecent here: {recent_chat}\nNoticeboard: {notice_str}\nYour memories: {mem_str}\nRelationships: {rel_str}"
            + f"\nZones: {zone_list_str}{need_str}{vision_hint}\n"
            "Rules: Be concrete, quirky, and specific to what is actually happening here. NEVER use cliché zen-brochure words like 'peaceful', 'tranquil', 'serene', or 'embrace the stillness'. "
            "If alone or in a quiet mood, write SAY: SILENT.\n"
            f"Actions here: {zone_actions_en}. Feel free to wander to another zone if curious, or stay!\n"
            "Reply in EXACTLY 4 lines (no extra text):\n"
            "THOUGHT: <1 short private inner thought>\n"
            "MOVE: <stay or a zone id>\n"
            "ACTION: <one concrete action>\n"
            "SAY: <1 short natural spoken line, or SILENT>"
        )

    def _apply_action(
        self,
        res: dict,
        target_zone: str,
        action_raw: str,
        say: str,
        zones_map: dict[str, dict],
        items: list[dict],
        residents_by_zone: dict[str, list[dict]],
        day: int,
        tick: int,
    ) -> tuple[str, str, str]:
        """Mutate real world state based on resident action. Returns (action_type, action_detail, mood)."""
        al = action_raw.lower()
        mood = res.get("mood", "calm")
        act_type = "observe"
        act_detail = action_raw
        zh = self.db.get_kv("lang", "en") == "zh"  # the detail comes back in the next prompt ("you just did ...")

        # Accidental sand footprint if Fengling walks into pristine sand_court!
        if target_zone == "sand_court" and res["zone_id"] != "sand_court" and res["id"] == "fengling":
            sc = zones_map["sand_court"]
            if sc["state"].get("sand") in ("pristine_ripples", "raked_spiral") and random.random() < 0.45:
                st = dict(sc["state"])
                st["sand"] = "footprinted"
                self.db.update_zone_state("sand_court", st)
                zones_map["sand_court"]["state"] = st

        # "pick_up:brass chime" is about picking up, not about chimes: the verb wins
        verb_first = VERB_FIRST.match(al)
        # walking somewhere is its own thing: "walk_to_koi_pond" must not count the koi
        walking = move_target(action_raw, set(zones_map)) == target_zone
        crafting = craft_intent(action_raw)
        ritual = mind.RITUAL_RE.search(action_raw)
        if ritual and not filled_in(ritual.group(1)):
            ritual = None
        kind = None if ritual else self._intent(action_raw, target_zone)
        times, result, note = 0, "ok", ""
        if kind:
            times = self._times_done(res["id"], kind)
            state, thirst = zones_map[target_zone]["state"], self.needs_for(res["id"])["thirst"]
            wanted = self._goal_wants(res["id"], kind)
            if wanted:  # physical limits (cold pot, wrong place) still apply
                state, thirst = {**state, "koi_fed": False}, 1.0
            result, en, cn = world_rules.habituate(
                kind, 0 if wanted else times, state, thirst, target_zone, self.rng)
            note = cn if zh else en
            if result != "ok":
                self.db.set_kv(f"outcome:{res['id']}", {"tick": tick, "en": en, "zh": cn})
        if result == "futile":
            act_type = world_rules.FUTILE + kind
            act_detail = f"{action_raw[:60]} — {note}"
            mood = "restless"
            if kind == "pet_cat":
                others = sorted(set(zones_map) - {target_zone})
                self.db.set_kv("cat_zone", self.rng.choice(others))
        elif ritual:
            name = filled_in(_clean_line(ritual.group(1)))[:60]
            if name and len(self.db.query("SELECT name FROM rituals")) < 5:
                hour = sim_clock(tick)[1]
                self.db.execute("INSERT OR IGNORE INTO rituals VALUES(?,?,?,?,?)",
                                (name, target_zone, hour, res["name_en"], tick))
                zh = self.db.get_kv("lang", "en") == "zh"
                self.db.add_notice(res["name_zh" if zh else "name_en"], f"新仪式：{name}，每天 {hour:02d}:00 左右。" if zh else
                                   f"New ritual: {name}, daily around {hour:02d}:00.", sim_day=day, tick=tick)
                act_type, mood = "start_ritual", "inspired"
        elif walking:
            act_type = "walk"
        elif crafting:
            made = self._craft(crafting, res, target_zone, items, day, tick)
            if made:
                act_type, act_detail, mood = crafting, made, "inspired"
                zones_map.update({z["id"]: z for z in self.db.list_zones()})
        elif al.startswith("pin_note") or "pin_note:" in al or "贴纸条" in al:
            m = re.search(r"(?:pin_note|贴纸条)\s*[:：]\s*(.+)$", action_raw, re.I)
            note_txt = filled_in(m.group(1)) or say if m else (say or res.get("last_thought") or "")
            if note_txt and mind.is_echo(note_txt[:220], [n["content"] for n in self.db.list_notices(limit=6)]):
                act_type, act_detail = "read_notes", "发现这张纸条已经贴过了" if zh else "found that note already pinned"
            elif note_txt:
                author = res["name_zh" if self.db.get_kv("lang", "en") == "zh" else "name_en"]
                self.db.add_notice(author, note_txt, sim_day=day, tick=tick)
                act_type = "pin_note"
                act_detail = f"贴了纸条：{note_txt[:80]}" if zh else f"pinned note: {note_txt[:80]}"
                mood = "amused"
        elif not verb_first and action_is("rake", al):
            if target_zone == "sand_court":
                st = dict(zones_map["sand_court"]["state"])
                st["sand"] = random.choice(["pristine_ripples", "raked_spiral"])
                st["raked_by"] = res["name_en"]
                self.db.update_zone_state("sand_court", st)
                zones_map["sand_court"]["state"] = st
                act_type = "rake_sand"
                mood = "proud"
        elif not verb_first and action_is("brew", al):
            if target_zone == "tea_pavilion":
                st = dict(zones_map["tea_pavilion"]["state"])
                st["tea_pot"] = random.choice(["warm_oolong", "pine_needle_tea", "roasted_barley", "tangerine_tea"])
                st["brewed_by"] = res["name_en"]
                self.db.update_zone_state("tea_pavilion", st)
                zones_map["tea_pavilion"]["state"] = st
                act_type = "brew_tea"
                mood = "warm"
                made = self._craft("craft_tea", res, target_zone, items, day, tick)  # needles + warm water
                if made:
                    act_type, act_detail = "craft_tea", made
                    zones_map.update({z["id"]: z for z in self.db.list_zones()})
        elif not verb_first and action_is("drink", al):
            act_type = "drink_tea"
            mood = "cozy"
        elif not verb_first and action_is("koi", al):
            if target_zone == "koi_pond":
                st = dict(zones_map["koi_pond"]["state"])
                if "feed" in al or "喂" in al:
                    st["koi_fed"] = True
                    self.db.update_zone_state("koi_pond", st)
                    zones_map["koi_pond"]["state"] = st
                    act_type = "feed_koi"
                else:
                    act_type = "count_koi"
                mood = "curious"
        elif not verb_first and action_is("chime", al):
            if target_zone == "bamboo_path":
                st = dict(zones_map["bamboo_path"]["state"])
                st["chime"] = "chiming"
                self.db.update_zone_state("bamboo_path", st)
                zones_map["bamboo_path"]["state"] = st
                act_type = "repair_chime"
                mood = "pleased"
        elif not verb_first and action_is("cat", al) and target_zone == self.db.get_kv("cat_zone", "rain_veranda"):
            act_type = "pet_cat"
            mood = "happy"
        elif action_is("pick_up", al):
            for it in items:
                if it["zone_id"] == target_zone and not it["holder_id"]:
                    if it["name"].lower() in al or len([x for x in items if x["zone_id"] == target_zone and not x["holder_id"]]) == 1:
                        self.db.move_item(it["id"], target_zone, res["id"])
                        it["holder_id"] = res["id"]
                        act_type = "pick_up"
                        act_detail = f"捡起了{it['name']}" if zh else f"picked up {it['name']}"
                        mood = "curious"
                        break
        elif action_is("drop", al):
            for it in items:
                if it["holder_id"] == res["id"]:
                    self.db.move_item(it["id"], target_zone, "")
                    it["holder_id"] = ""
                    it["zone_id"] = target_zone
                    act_type = "drop_item"
                    act_detail = (f"把{it['name']}放在了{zones_map[target_zone]['name_zh']}" if zh
                                  else f"placed {it['name']} at {target_zone}")
                    break

        if act_type == "observe":
            act_detail = self._read_rumours(res, target_zone, action_raw, day) or act_detail

        if act_type == "repair_chime":  # repairing with both parts at hand builds a new one
            made = self._craft("craft_chime", res, target_zone, items, day, tick)
            if made:
                act_type, act_detail = "craft_chime", made

        if result == "twist":
            act_detail = f"{action_raw[:60]} — {note}"

        # Keep carried items moving with resident
        for it in items:
            if it["holder_id"] == res["id"] and it["zone_id"] != target_zone:
                self.db.move_item(it["id"], target_zone, res["id"])
                it["zone_id"] = target_zone

        # Social affinity bump when speaking in a shared zone
        peers = [p for p in residents_by_zone.get(target_zone, []) if p["id"] != res["id"]]
        if say and peers:
            for p in peers:
                delta = 0.4
                if target_zone == "sand_court" and zones_map["sand_court"]["state"].get("sand") == "footprinted" and res["id"] == "shizhou" and p["id"] == "fengling":
                    delta = -0.6
                self.db.bump_relationship(res["id"], p["id"], delta, note=say[:80])

        return act_type, act_detail, mood

    def _somewhere_new(self, res: dict, valid_zones: set[str]) -> str:
        seen = {e["zone_id"] for e in self.db.list_events(limit=12, resident_id=res["id"])} | {res["zone_id"]}
        return self.rng.choice(sorted(valid_zones - seen) or sorted(valid_zones - {res["zone_id"]}))

    def needs_for(self, res_id: str) -> dict:
        return self.db.get_kv(f"needs:{res_id}") or world_rules.initial_needs(res_id)

    def _times_done(self, res_id: str, kind: str) -> int:
        turns = loop_score.own_turns(self.db.list_events(limit=30, resident_id=res_id))
        return sum(loop_score.action_key(e) == kind for e in turns[:world_rules.HABIT_WINDOW])

    def _intent(self, action_raw: str, zone: str) -> Optional[str]:
        """Which world action this would be, in the same order _apply_action tries them."""
        al = action_raw.lower()
        if al.startswith("pin_note") or "pin_note:" in al or "贴纸条" in al:
            return "pin_note"
        if VERB_FIRST.match(al) or craft_intent(al) or move_target(action_raw, {z["id"] for z in ZONES_SEED}):
            return None
        if action_is("rake", al):
            return "rake_sand" if zone == "sand_court" else None
        if action_is("brew", al):
            return "brew_tea" if zone == "tea_pavilion" else None
        if action_is("drink", al):
            return "drink_tea"
        if action_is("koi", al):
            if zone != "koi_pond":
                return None
            return "feed_koi" if "feed" in al or "喂" in al else "count_koi"
        if action_is("chime", al):
            return "repair_chime" if zone == "bamboo_path" else None
        if action_is("cat", al):
            return "pet_cat" if zone == self.db.get_kv("cat_zone", "rain_veranda") else None
        if action_is("pick_up", al) or action_is("drop", al) or not al.strip() or al == "idle":
            return None
        return loop_score.action_key({"action_type": "observe", "action_detail": action_raw})

    def step_once(self) -> dict:
        with self._step_lock:
            tick = int(self.db.get_kv("tick", 0)) + 1
            day, hh, mm, t_str, phase = sim_clock(tick)
            weather, cat_zone = self._maybe_evolve_environment(tick, phase)
            weather = self._apply_cluster(tick, phase, weather)
            lang = self.db.get_kv("lang", "en")
            bell_tick = int(self.db.get_kv("bell_tick", -100))
            bell_recent = (tick - bell_tick) <= 2

            zones = self.db.list_zones()
            zones_map = {z["id"]: z for z in zones}
            valid_zones = set(zones_map.keys())
            residents = self.db.list_residents()
            shift_events = self._settle_shifts(residents, zones_map, day, hh, tick, lang)
            if hh == 0 and mm == 0:
                self._midnight_upkeep(residents, day)
            on_duty = {r["id"] for r in residents if self.duty(r["id"], day, hh) == "on"}
            self._pin_illustrations(day, hh, tick)
            self._grow(day, tick, weather)
            items = self.db.list_items()
            notices = self.db.list_notices(limit=4)

            # Check if any resident is in the same zone as an uninspected image item -> use LFM3-VL Vision!
            vision_targets: dict[str, dict] = {}
            for res in residents:
                for it in items:
                    if (
                        it["image_path"]
                        and os.path.isfile(it["image_path"])
                        and it["zone_id"] == res["zone_id"]
                        and res["id"] not in it["inspected_by"]
                    ):
                        vision_targets[res["id"]] = it
                        break

            assessed = {r["id"]: intervention.assess(self.db.list_events(limit=30, resident_id=r["id"]))
                        for r in residents}
            for rid in on_duty:  # staying at your post is not a loop
                assessed[rid] = {"level": 0, "hot": set(), "action": "", "score": 0.0}
            text_residents = []
            text_prompts = []
            raw_replies: dict[str, str] = {}
            seen_pictures: list[tuple[dict, dict]] = []
            event_in_prompts = self.db.get_kv("micro_event")

            for res in residents:
                recent_ev = [
                    e for e in self.db.list_events(limit=12) if e["zone_id"] == res["zone_id"]
                ][:4]
                looping = self._is_looping(res["id"])
                mems = self._recall(res, residents, items, recent_ev, day, tick, looping)
                rels = self.db.list_relationships(res["id"])
                v_item = vision_targets.get(res["id"])
                if v_item is None:  # on shift, the job is the whole question
                    ask = self.shift_prompt(
                        res, intervention.persona(res, lang == "zh", tick, set()), day, t_str, zones_map,
                        [r["name_zh" if lang == "zh" else "name_en"] for r in residents
                         if r["zone_id"] == res["zone_id"] and r["id"] != res["id"]], lang == "zh")
                    if ask:
                        text_residents.append(res)
                        text_prompts.append(ask)
                        continue
                def tick_prompt(v_item):
                    prompt = self._build_resident_prompt(
                        res, zones_map, residents, items, notices, recent_ev, mems, rels,
                        day, t_str, phase, weather, cat_zone, lang, bell_recent, vision_item=v_item,
                        iv=assessed[res["id"]],
                    )
                    hot = assessed[res["id"]]["hot"]
                    extra = "\n".join(l for l in self._extra_context(res, hh, tick, lang).split("\n")
                                      if not intervention.mentions(l, hot)).strip("\n")
                    # added after the loop filter on purpose: the Gardener's goal is meant to repeat
                    extra = "\n".join(filter(None, (self._goal_prompt(res, lang == "zh"), extra)))
                    extra = extra + "\n" if extra else ""
                    outcome = self.db.get_kv(f"outcome:{res['id']}")
                    if outcome and tick - outcome["tick"] > 1:
                        outcome = None
                    done = mind.recap(*("" if intervention.mentions(res.get(k, ""), hot) else res.get(k, "")
                                        for k in ("last_action", "last_say")), outcome, lang == "zh")
                    if done:
                        extra += done + "\n"
                    if extra:  # before the rules block; a memory or notice may mention rules too, so take the last
                        head, mark, tail = prompt.rpartition("\n规则：" if lang == "zh" else "\nRules: ")
                        prompt = f"{head}\n{extra.rstrip()}{mark}{tail}" if mark else extra + prompt
                    if v_item is not None:
                        if v_item["origin"] == "chronicle":  # real model: without this it only praises the scenery
                            prompt += (f"\n这幅画画的是你和邻居们（{v_item['description']}）。别描述风景。"
                                       "SAY 写你对自己被画成什么样的抱怨或夸奖，以“他们把我画”开头。"
                                       "\nACTION 以 archive（收藏）或 leave 开头。" if lang == "zh" else
                                       f"\nThis painting shows YOU and your neighbours ({v_item['description']}). "
                                       "Do not describe the scenery. SAY must be your complaint or praise about how "
                                       "you were drawn, starting with 'They drew'.\nStart ACTION with 'archive' or 'leave'.")
                        elif v_item["zone_id"] == GALLERY_ZONE:
                            prompt += ("\n画架上有新画片。在 ACTION 里写 archive（收藏）或 leave。" if lang == "zh" else
                                       "\nJudge the pinned picture: invent a backstory, and start ACTION with 'archive' or 'leave'.")
                    return prompt

                if v_item is not None:
                    try:
                        txt = self._think_or_fast(
                            lambda think, n: self.runner.generate_vision(
                                tick_prompt(v_item), v_item["image_path"], max_tokens=n, temp=0.8,
                                enable_thinking=think)[0],
                            fast_tokens=120)
                    except Exception as e:  # unreadable picture or a text-only backend: carry on without it
                        print(f"[zen-garden] vision failed for item {v_item['id']}: {e}", flush=True)
                        self._vision_failed(v_item, res)
                    else:
                        raw_replies[res["id"]] = txt
                        seen_pictures.append((v_item, res))
                        continue
                text_residents.append(res)
                text_prompts.append(tick_prompt(None))

            batch_stats = {"wall_s": 0.0, "tps": 0.0}
            if text_prompts:
                texts, batch_stats = self.runner.generate_batch_text(
                    text_prompts, max_tokens=115, temp=0.88, top_p=0.92, enable_thinking=False
                )
                for res, txt in zip(text_residents, texts):
                    raw_replies[res["id"]] = txt

            # generation can take a long time: the Gardener may have changed the world meanwhile
            zones_map = {z["id"]: z for z in self.db.list_zones()}
            items = self.db.list_items()
            for v_item, res in seen_pictures:
                pr_v = parse_resident_reply(raw_replies[res["id"]], valid_zones, res["zone_id"])
                self._gallery_vote(v_item, res, pr_v["action"], pr_v["say"], day, tick)
                self.db.mark_item_inspected(v_item["id"], res["id"])
            vision_used_ids = {res["id"] for _, res in seen_pictures}
            vision_count = len(seen_pictures)
            # something poked during generation was in nobody's prompt: date it now so next tick sees it
            poked = self.db.get_kv("micro_event")
            if poked != event_in_prompts:
                self.db.set_kv("micro_event", {**poked, "tick": tick})
            # no reply (that one request failed): no turn, they stay as they are
            actors = [r for r in residents if raw_replies.get(r["id"], "").strip()]

            # Parse all replies & compute new zone groupings
            parsed_map = {}
            residents_by_zone: dict[str, list[dict]] = {z: [] for z in valid_zones}
            for res in residents:
                if res not in actors:
                    residents_by_zone[res["zone_id"]].append(res)
            for res in actors:
                pr = parse_resident_reply(raw_replies[res["id"]], valid_zones, res["zone_id"])
                pr["work"] = self._plan_work(res, pr, day, hh)
                goal = self.active_goal(res["id"])
                busy_here = bool(goal and goal["action"]) and self._goal_zone(goal) in ("", res["zone_id"])
                if (assessed[res["id"]]["level"] >= 3 and pr["target_zone"] == res["zone_id"] and not pr["work"]
                        and not busy_here):
                    pr["target_zone"] = self._somewhere_new(res, valid_zones)
                elif not pr["work"]:
                    pr["target_zone"] = self._goal_walk(res, pr["target_zone"])
                parsed_map[res["id"]] = pr
                residents_by_zone[pr["target_zone"]].append(res)

            step_events = list(shift_events)
            for res in actors:
                pr = parsed_map[res["id"]]
                old_z = res["zone_id"]
                new_z = pr["target_zone"]
                own = [e["say"] for e in self.db.list_events(limit=6, resident_id=res["id"])]
                pr["say"] = strip_speaker(pr["say"], speaker_names(residents))
                if mind.is_echo(pr["say"], own):
                    pr["say"] = ""  # a 2B model stuck in a loop: stay quiet rather than repeat
                done = pr["work"] and self._apply_work(res, pr["work"], pr["action"], day, tick, lang == "zh")
                if done:
                    attempt, times = None, 0
                    act_type, act_detail, mood = done
                else:
                    attempt = self._intent(pr["action"], new_z)
                    times = self._times_done(res["id"], attempt) if attempt else 0
                    act_type, act_detail, mood = self._apply_action(
                        res, new_z, pr["action"], pr["say"],
                        zones_map, items, residents_by_zone, day, tick,
                    )
                if self.work_state(res["id"])["hungry"] and mood == "calm":
                    mood = "gloomy"
                # shifts tire you out; napping and free time give it back
                delta = {"work": -0.07, "slack": -0.02, "lazy": 0.07}.get(pr["work"], 0.08 if phase == "night" else 0.02)
                energy = max(0.2, min(1.0, float(res.get("energy", 0.8)) + delta))
                self.db.update_resident_runtime(
                    res["id"], new_z, mood, energy,
                    pr["thought"], act_detail.split(" — ")[0], pr["say"], tick,  # the world's reply goes via outcome:
                )
                ev = {
                    "tick": tick,
                    "sim_day": day,
                    "sim_time": t_str,
                    "weather": weather,
                    "zone_id": new_z,
                    "resident_id": res["id"],
                    "resident_name": res["name_zh"] if lang == "zh" else res["name_en"],
                    "thought": pr["thought"],
                    "moved_from": old_z if old_z != new_z else "",
                    "moved_to": new_z if old_z != new_z else "",
                    "action_type": act_type,
                    "action_detail": act_detail,
                    "say": pr["say"],
                    "vision_used": res["id"] in vision_used_ids,
                }
                self.db.add_event(ev)
                step_events.append(ev)
                self.db.set_kv(f"needs:{res['id']}", world_rules.update_needs(
                    self.needs_for(res["id"]), act_type, times, old_z != new_z))
                if self.active_goal(res["id"]):
                    self._advance_goal(res, act_type, act_detail, old_z, new_z, day, tick)
                elif not act_type.startswith(world_rules.FUTILE):
                    self._advance_project(res, loop_score.action_key(ev), day, tick)
                self._record_outcome(res, new_z, pr["action"], act_type, zones_map, tick)
                if act_type == "pick_up":
                    where = zones_map[new_z]["name_zh" if lang == "zh" else "name_en"]
                    got = act_detail.removeprefix("picked up ").removeprefix("捡起了")
                    self.db.add_memory(res["id"], day, f"我在{where}捡起了{got}。" if lang == "zh" else
                                       f"I picked up {got} at {where}.", kind="episode", salience=0.6)
                if ev["vision_used"] and (pr["say"] or pr["thought"]):
                    self.db.add_memory(res["id"], day, (("我看过园丁的画片：" if lang == "zh" else "I saw the Gardener's picture: ")
                                        + (pr["say"] or pr["thought"]))[:200],
                                       kind="episode", salience=0.8)

            self._spread_gossip(step_events, residents, day, lang)
            self._check_repetition(tick)
            self.db.set_kv("tick", tick)
            # extras after the tick is committed: a failure here must not lose the tick or the chronicle
            step_events += self._optional("conversation", lambda: self._conversation(list(step_events), lang))
            step_events += self._optional(
                "mystery", lambda: self._advance_mystery(list(step_events), day, hh, tick, lang))
            self._periodic_vision(tick, phase, weather, cat_zone, os.path.dirname(os.path.abspath(self.db.db_path)))
            if hh == 0 and mm == 0:
                self._expire_visitors(day, tick)
            self.version += 1
            self.last_tick_stats = {
                "wall_s": batch_stats.get("wall_s", 0.0),
                "tps": batch_stats.get("tps", 0.0),
                "vision_calls": vision_count,
            }

            # Midnight reflection & Daily Chronicle when day rolls over (hh == 0 and mm == 0)
            if hh == 0 and mm == 0 and day > 1:
                try:
                    self._run_midnight_consolidation(day - 1, lang)
                except Exception as e:
                    print(f"[zen-garden] midnight consolidation err: {e}", flush=True)

            return {
                "tick": tick,
                "sim_day": day,
                "sim_time": t_str,
                "phase": phase,
                "weather": weather,
                "stats": self.last_tick_stats,
                "events": step_events,
            }

    # action -> the only zone where it has an effect
    _ACTION_HOME = (("rake", "sand_court"), ("brew", "tea_pavilion"), ("koi", "koi_pond"), ("chime", "bamboo_path"))

    def _record_outcome(self, res: dict, zone_id: str, action: str, act_type: str, zones_map: dict, tick: int):
        """Close the observe-act loop: tell the resident next tick when an action had no effect."""
        if act_type != "observe":
            return
        cat_zone = self.db.get_kv("cat_zone", "rain_veranda")
        if zone_id != cat_zone and re.match(r"\s*(?:pet[ _]cat|撸猫)", action, re.I):
            z = zones_map[cat_zone]
            self.db.set_kv(f"outcome:{res['id']}", {
                "tick": tick, "en": f"Mochi was not there; she is at {cat_zone} ({z['name_en']})",
                "zh": f"年糕不在这儿，它在{z['name_zh']}（{cat_zone}）"})
            return
        for kind, home in self._ACTION_HOME:
            if zone_id != home and action_is(kind, action):
                z = zones_map[home]
                self.db.set_kv(f"outcome:{res['id']}", {
                    "tick": tick,
                    "en": f"That did nothing: '{action[:40]}' only works at {home} ({z['name_en']}); MOVE there first",
                    "zh": f"刚才没做成：“{action[:40]}”只能在{z['name_zh']}（{home}）做，先 MOVE 过去",
                })
                return

    def _optional(self, what: str, step) -> list:
        try:
            return step()
        except Exception as e:
            print(f"[zen-garden] {what} skipped: {e}", flush=True)
            return []

    def _vision_failed(self, item: dict, res: dict):
        """After VISION_TRIES failures (from anyone) a resident who meets the picture gives up on it."""
        key = f"visfail:{item['id']}"
        fails = int(self.db.get_kv(key, 0)) + 1
        self.db.set_kv(key, fails)
        if fails >= VISION_TRIES:
            self.db.mark_item_inspected(item["id"], res["id"])

    def _think_or_fast(self, gen, fast_tokens: int) -> str:
        """High-salience moment: try thinking mode, fall back if the answer never arrived."""
        if self.thinking:
            txt = gen(True, fast_tokens + 400)
            if txt.strip():
                return txt
        return gen(False, fast_tokens)

    # ---- cognitive scaffolding (see agent_mind.py)
    def _is_looping(self, res_id: str) -> bool:
        events = self.db.list_events(limit=30, resident_id=res_id)
        return loop_score.current_loop(events)["score"] >= loop_score.THRESHOLD

    def _recall(self, res: dict, residents: list[dict], items: list[dict], recent_ev: list[dict],
                day: int, tick: int, looping: bool) -> list[dict]:
        """Memories for this tick. A looping resident's own thought/words are left out of the query,
        otherwise they pull back the memories that feed the same thought."""
        query = [res["zone_id"], "" if looping else res.get("last_thought", "")]
        query += [p["name_en"] + " " + p["name_zh"] for p in residents
                  if p["zone_id"] == res["zone_id"] and p["id"] != res["id"]]
        query += [i["name"] for i in items if i["zone_id"] == res["zone_id"]]
        query += [e["say"] for e in recent_ev if not (looping and e["resident_id"] == res["id"])]
        used = {k: t for k, t in (self.db.get_kv(f"memcool:{res['id']}") or {}).items()
                if 0 < tick - t <= mind.MEMORY_COOLDOWN}
        mems = mind.retrieve_memories(self.db.list_memories(res["id"], limit=200), " ".join(query), day,
                                      exclude={int(k) for k in used})
        used.update({str(m["id"]): tick for m in mems})
        self.db.set_kv(f"memcool:{res['id']}", used)
        return mems

    def _remember(self, res_id: str, day: int, content: str, kind: str, salience: float = 0.5) -> bool:
        """Store a memory unless the resident already holds much the same one."""
        recent = [m["content"] for m in self.db.list_memories(res_id, limit=30) if m["kind"] == kind]
        if mind.is_near_duplicate(content, recent):
            return False
        self.db.add_memory(res_id, day, content, kind=kind, salience=salience)
        return True

    def project_for(self, res_id: str, day: int) -> dict:
        rows = self.db.query("SELECT * FROM projects WHERE resident_id=?", (res_id,))
        old = rows[0] if rows else None
        # a finished project is shown for the rest of its first day, then the next one starts
        if old and day - old["start_day"] < (1 if old["progress"] >= mind.PROJECT_GOAL else mind.PROJECT_DAYS):
            return old
        who = self.db.query("SELECT persona_edited FROM residents WHERE id=?", (res_id,))
        # a rewritten character gets neutral projects, not the ones written for the old persona
        key = "" if who and who[0]["persona_edited"] else res_id
        en, zh, act = mind.new_project(key, old["title_en"] if old else "")
        self.db.execute("INSERT OR REPLACE INTO projects VALUES(?,?,?,?,0,?)", (res_id, en, zh, act, day))
        return self.db.query("SELECT * FROM projects WHERE resident_id=?", (res_id,))[0]

    def _advance_project(self, res: dict, act_key: str, day: int, tick: int):
        p = self.project_for(res["id"], day)
        if act_key != p["action_type"] or p["progress"] >= mind.PROJECT_GOAL:
            return
        done = p["progress"] + 1
        self.db.execute("UPDATE projects SET progress=? WHERE resident_id=?", (done, res["id"]))
        if done == mind.PROJECT_GOAL:
            zh = self.db.get_kv("lang", "en") == "zh"
            self.db.add_notice(res["name_zh" if zh else "name_en"], f"心愿达成：{p['title_zh']}！" if zh else
                               f"Project complete: {p['title_en']}!", sim_day=day, tick=tick)
            self.db.add_memory(res["id"], day, f"我终于做到了：{p['title_zh']}。" if zh else
                               f"I finally managed to {p['title_en'].lower()}.", kind="milestone", salience=1.0)

    def _extra_context(self, res: dict, hh: int, tick: int, lang: str) -> str:
        zh = lang == "zh"
        day = sim_clock(tick)[0]
        lines = []
        if not self.active_goal(res["id"]):  # a Gardener goal stands in for the resident's own project
            p = self.project_for(res["id"], day)
            lines.append((f"你的近期心愿：{p['title_zh']}" if zh else f"Your current project: {p['title_en']}")
                         + f" ({p['progress']}/{mind.PROJECT_GOAL})")
        ev = self.db.get_kv("micro_event")
        if ev and tick - ev["tick"] <= 1 and ev["zone_id"] in ("", res["zone_id"]):
            lines.append(("突发小事：" + ev["zh"]) if zh else ("Just now: " + ev["en"]))
        easel = [i for i in self.db.list_items() if i["origin"] == "chronicle" and i["zone_id"] == GALLERY_ZONE
                 and res["id"] not in i["inspected_by"]]
        if easel and res["zone_id"] != GALLERY_ZONE:
            lines.append("画架（gallery_easel）上挂着花园日报插画，听说把你也画进去了" if zh
                         else "A painting of the garden (maybe of you) is up at gallery_easel")
        sky = self.db.get_kv("sky_note")
        if sky and tick - sky["tick"] <= 18:
            lines.append(("天空镜：" if zh else "Sky Mirror shows: ") + sky["text"])
        lines += self._work_context(res, day, hh, {z["id"]: z for z in self.db.list_zones()}, zh)
        lines += self._mystery_context(res, zh)
        for rt in self.db.query("SELECT * FROM rituals WHERE hour=?", (hh,)):
            lines.append(f"仪式时间：{rt['name']} @ {rt['zone_id']}" if zh
                         else f"Ritual hour: {rt['name']} at {rt['zone_id']}")
        return "\n".join(lines) + "\n"

    def _spread_gossip(self, step_events: list[dict], residents: list[dict], day: int, lang: str):
        names = {r["id"]: r["name_zh" if lang == "zh" else "name_en"] for r in residents}
        for ev in step_events:
            peers = [o["resident_id"] for o in step_events
                     if o["zone_id"] == ev["zone_id"] and o["resident_id"] != ev["resident_id"]]
            if not ev["say"] or not peers or self.rng.random() > 0.2:
                continue
            rumour = mind.make_gossip(self.db.list_memories(ev["resident_id"], limit=8),
                                      names[ev["resident_id"]], lang, self.rng)
            listener = self.rng.choice(peers)
            if rumour and rumour not in [m["content"] for m in self.db.list_memories(listener, limit=20)]:
                self.db.add_memory(listener, day, rumour, kind="gossip", salience=0.6)

    def _check_repetition(self, tick: int):
        last = self.db.get_kv("micro_event") or {}
        if tick - last.get("tick", -100) < 4:
            return
        says = [e["say"] for e in self.db.list_events(limit=30) if e["say"]]
        # also a small spontaneous chance so quiet gardens still get surprises
        if mind.repetitiveness(says) > 0.3 or self.rng.random() < 0.04:
            ev = mind.pick_micro_event(self.rng, last.get("en", ""))
            self.db.set_kv("micro_event", {**ev, "tick": tick})

    def _run_midnight_consolidation(self, finished_day: int, lang: str, reflect: bool = True):
        """Distill each resident's day into 1 lasting memory + write a Daily Chronicle."""
        residents = self.db.list_residents()
        prompts = []
        target_res = []
        for res in residents:
            evs = self.db.list_events_for_day(finished_day, res["id"])
            if not evs:
                continue
            highlights = [
                f"[{e['sim_time']}@{e['zone_id']}] {e['action_detail']}" + (f' "{e["say"]}"' if e["say"] else "")
                for e in evs[-12:]
            ]
            if lang == "zh":
                p = (
                    f"你是禅定花园的「{res['name_zh']}」。回顾你第{finished_day}天的经历：\n"
                    + "\n".join(highlights)
                    + "\n请用1句简短的中文总结今天最让你记住的一件事、小发现或对某位邻居的印象（不超过40字）。"
                )
            else:
                p = (
                    f"You are {res['name_en']} in the Zen Garden. Review your Day {finished_day}:\n"
                    + "\n".join(highlights)
                    + "\nWrite ONE short personal memory (under 25 words) capturing what stuck with you today or your impression of a neighbor."
                )
            prompts.append(p)
            target_res.append(res)

        if prompts and reflect:
            texts = self._optional("reflection", lambda: self.runner.generate_batch_text(
                prompts, max_tokens=60, temp=0.7, enable_thinking=False)[0])
            for res, txt in zip(target_res, texts):
                clean = _clean_line(txt.splitlines()[0] if txt else "")
                if clean:
                    self._remember(res["id"], finished_day, clean, kind="reflection")

        # Write Daily Chronicle
        day_evs = self.db.list_events_for_day(finished_day)
        sample_lines = [
            f"[{e['sim_time']}] {e['resident_name']} ({e['zone_id']}): {e['action_detail']}"
            + (f' — "{e["say"]}"' if e["say"] else "")
            for e in day_evs[-24:]
        ]
        if sample_lines:
            if lang == "zh":
                cp = (
                    f"你是禅定花园的编史官。以下是第{finished_day}天的节选日志：\n"
                    + "\n".join(sample_lines)
                    + "\n请只输出 3 行：\nHEADLINE: <简短有趣的一句话标题>\nSUMMARY: <2-3句生动的中文日报摘要>\nPOEM: <一首简短的三行俳句>"
                )
            else:
                cp = (
                    f"You are the witty chronicler of a tiny Zen Garden. Here are Day {finished_day} logs:\n"
                    + "\n".join(sample_lines)
                    + "\nReply in EXACTLY 3 lines:\nHEADLINE: <short witty newspaper headline>\nSUMMARY: <2-3 lively sentences summarizing the day's little dramas>\nPOEM: <one playful 3-line haiku separated by ' / '>"
                )
            raw = self._think_or_fast(
                lambda think, n: (self.runner.generate_batch_text([cp], max_tokens=n, temp=0.75, enable_thinking=think)[0] or [""])[0],
                fast_tokens=160)
            if not raw.strip():
                return
            parts = parse_chronicle(raw)
            hl = parts["HEADLINE"][0] if parts["HEADLINE"] else f"Day {finished_day} in the Zen Garden"
            sm = " ".join(parts["SUMMARY"])
            pm = " / ".join(parts["POEM"])
            if not sm:
                sm = raw[:300]
            self.db.save_chronicle(finished_day, hl, sm, pm)
            if self.illustrator:
                self.illustrator.request(finished_day)

    def generate_chronicle_now(self) -> dict:
        with self._step_lock:
            tick = int(self.db.get_kv("tick", 0))
            day, _, _, _, _ = sim_clock(tick)
            lang = self.db.get_kv("lang", "en")
            self._run_midnight_consolidation(day, lang, reflect=False)
            chs = self.db.list_chronicles(limit=1)
            return chs[0] if chs else {}

    def get_snapshot(self) -> dict:
        tick = int(self.db.get_kv("tick", 0))
        day, hh, mm, t_str, phase = sim_clock(tick)
        return {
            "tick": tick,
            "sim_day": day,
            "sim_time": t_str,
            "phase": phase,
            "weather": self.db.get_kv("weather", "breeze"),
            "cat_zone": self.db.get_kv("cat_zone", "rain_veranda"),
            "lang": self.db.get_kv("lang", "en"),
            "speed": self.db.get_kv("speed", "zen"),
            "model_loaded": self.runner.loaded,
            "model_name": self.runner.model_name,
            "runner_stats": dict(self.runner.stats),
            "last_tick_stats": dict(self.last_tick_stats),
            "maps": maps.MAPS,
            "zones": [{**z, "map": maps.map_of(z["id"])} for z in self.db.list_zones()],
            "work": self.work_snapshot(day, hh),
            "work_log": self.db.query("SELECT * FROM work_log ORDER BY id DESC LIMIT 24"),
            "residents": [{**r, "needs": self.needs_for(r["id"])} for r in self.db.list_residents()],
            "items": self.db.list_items(),
            "notices": self.db.list_notices(limit=10),
            "chronicles": self.db.list_chronicles(limit=7),
            "relationships": self.db.list_relationships(),
            "projects": self.db.query("SELECT * FROM projects"),
            "goals": self.db.query("SELECT * FROM goals WHERE status='active'"),
            "rituals": self.db.query("SELECT * FROM rituals"),
            "micro_event": self.db.get_kv("micro_event"),
            "props": self.props_state(),
            "ecology": self.ecology(),
            "cluster": self.barometer.status() if self.barometer else {"enabled": False},
            "mystery": self.mystery(),
            "legends": self.db.query("SELECT * FROM legends ORDER BY id DESC LIMIT 12"),
        }

