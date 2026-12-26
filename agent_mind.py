"""
Cognitive scaffolding for tiny models: episodic retrieval (recency + salience + relevance),
gossip with telephone-game drift, anti-repetition micro-events, personal projects, rituals.
Pure Python, no model calls.
"""
import math
import random
import re

# ---------------------------------------------------------------- retrieval

_STOP = set("the and you your for with that this from was are but not have has had its into "
            "about they them then than there here what when who how she her his him".split())


def tokens(text: str) -> set[str]:
    text = (text or "").lower()
    out = {w for w in re.findall(r"[a-z]{3,}", text) if w not in _STOP}
    for run in re.findall(r"[\u4e00-\u9fff]+", text):
        out.update(run[i:i + 2] for i in range(max(1, len(run) - 1)))
    return out


MEMORY_COOLDOWN = 4  # ticks a memory rests after it was put in a prompt
_GIST_PREFIX = re.compile(r"^(?:Chatted with .*?; it ended on: |和.*?聊天：)")


def is_near_duplicate(text: str, others: list[str], threshold: float = 0.7) -> bool:
    """Same memory in other words? Overlap of stemmed topic words relative to the shorter text."""
    def words(t: str) -> set[str]:
        return {re.sub(r"(?:ing|ed|es|s)$", "", w) if len(w) > 4 else w for w in tokens(_GIST_PREFIX.sub("", t))}

    mine = words(text)
    for other in others:
        if _GIST_PREFIX.sub("", other).strip().lower() == _GIST_PREFIX.sub("", text).strip().lower():
            return True
        theirs = words(other)
        small = min(len(mine), len(theirs))
        if small >= 3 and len(mine & theirs) / small >= threshold:
            return True
    return False


def retrieve_memories(memories: list[dict], query: str, cur_day: int, k: int = 3,
                      exclude: set | None = None) -> list[dict]:
    """Generative-Agents style score. `memories` is newest-first."""
    q = tokens(query)
    if exclude:
        memories = [m for m in memories if m.get("id") not in exclude]

    def score(m: dict) -> float:
        t = tokens(m["content"])
        rel = len(q & t) / math.sqrt(len(q) * len(t)) if q and t else 0.0
        rec = 0.8 ** max(0, cur_day - int(m.get("sim_day", cur_day)))
        return rec + float(m.get("salience", 0.5)) + 2.0 * rel

    return sorted(memories, key=score, reverse=True)[:k]  # stable: ties keep newest


# ---------------------------------------------------------------- gossip

_DRIFT = [("seven", "nine"), ("one", "two"), ("a ", "a suspicious "), ("saw", "swears they saw"),
          ("quietly", "very loudly"), ("七", "九"), ("一个", "好几个"), ("好像", "肯定")]
GOSSIP_EN = "Heard from "
GOSSIP_ZH = "听"


def distort(text: str, rng: random.Random) -> str:
    """One small telephone-game change."""
    def pattern(word: str) -> str:  # English whole words only: "someone" is not "some two"
        return rf"\b{word.strip()}\b" if word.isascii() else word

    hits = [(a, b) for a, b in _DRIFT if re.search(pattern(a), text)]
    if not hits:
        return text
    a, b = rng.choice(hits)
    return re.sub(pattern(a), b.strip(), text, count=1)


def make_gossip(memories: list[dict], speaker_name: str, lang: str, rng: random.Random):
    """Pick a first-hand memory to pass on (second-hand rumours stop after one hop)."""
    fresh = [m for m in memories if m.get("kind") != "gossip"]
    if not fresh:
        return None
    body = distort(rng.choice(fresh[:5])["content"], rng)[:120]
    return f"{GOSSIP_ZH}{speaker_name}说：{body}" if lang == "zh" else f"{GOSSIP_EN}{speaker_name}: {body}"


# ---------------------------------------------------------------- anti-repetition

MICRO_EVENTS = [
    ("A frog leaps onto a lily pad with a loud plop.", "一只青蛙扑通一声跳上了睡莲叶。", "koi_pond"),
    ("A distant train whistle echoes over the wall.", "墙外远远传来一声火车汽笛。", ""),
    ("The tea kettle lid rattles loose.", "铁壶盖子咔哒咔哒地跳了起来。", "tea_pavilion"),
    ("A stray gust knocks a poem off the noticeboard.", "一阵怪风把告示栏上的一首诗吹落了。", "noticeboard"),
    ("A crow drops a shiny button onto the gravel.", "乌鸦把一颗亮纽扣丢在了白砂上。", "sand_court"),
    ("Something knocks three times inside the book cabin.", "旧书木屋里传来三声敲击。", "book_hut"),
    ("A bamboo stalk cracks sharply in the grove.", "竹林里有根竹子啪地裂响。", "bamboo_path"),
]


def repetitiveness(lines: list[str]) -> float:
    """0 = all fresh, 1 = every word trigram / Chinese 4-gram is a repeat."""
    grams: list[str] = []
    for line in lines:
        words = re.findall(r"[a-z']+|[\u4e00-\u9fff]", (line or "").lower())
        grams += [" ".join(words[i:i + 3]) for i in range(len(words) - 2)]
    if len(grams) < 6:
        return 0.0
    return 1.0 - len(set(grams)) / len(grams)


def pick_micro_event(rng: random.Random, last_text: str = "") -> dict:
    en, zh, zone = rng.choice([e for e in MICRO_EVENTS if e[0] != last_text])
    return {"en": en, "zh": zh, "zone_id": zone}


# ---------------------------------------------------------------- self-repetition & working memory

def similarity(a: str, b: str) -> float:
    """Word / CJK-bigram Jaccard, 0..1."""
    x, y = tokens(a), tokens(b)
    if not x or not y:
        return 1.0 if a.strip() and a.strip().lower() == b.strip().lower() else 0.0
    return len(x & y) / len(x | y)


def is_echo(line: str, recent: list[str], threshold: float = 0.8) -> bool:
    return bool(line) and any(similarity(line, r) >= threshold for r in recent if r)


def feeling(affinity: float, zh: bool) -> str:
    """A 2B model reads words far better than signed numbers."""
    for floor, en, cn in ((5, "close friend", "挚友"), (1.5, "likes", "有好感"),
                          (-0.5, "acquaintance", "点头之交"), (-3, "annoyed by", "有点不满")):
        if affinity >= floor:
            return cn if zh else en
    return "死对头" if zh else "rival of"


def recap(last_action: str, last_say: str, outcome: dict | None, zh: bool) -> str:
    """What I just did, so the model can continue instead of starting over."""
    parts = []
    if last_action:
        parts.append((f"你上一步：{last_action[:60]}") if zh else f"You just did: {last_action[:60]}")
    if last_say:
        parts.append((f"你刚说过“{last_say[:60]}”（别重复）") if zh
                     else f'You just said "{last_say[:80]}" (do not repeat it)')
    if outcome:
        parts.append(outcome["zh" if zh else "en"])
    return ("；" if zh else ". ").join(parts)


# ---------------------------------------------------------------- projects & rituals

# (title_en, title_zh, action key that advances it; see loop_score.action_key)
PROJECTS = {
    "shizhou": [("Rake a flawless spiral", "耙出一个完美的螺旋", "rake_sand"),
                ("Study how the three boulders sit", "琢磨三块庭石的摆法", "observe:admire stones"),
                ("Find a tea that steadies the hands", "找一款能稳住手的茶", "drink_tea")],
    "chamian": [("Invent the perfect autumn tea", "发明完美的秋日茶", "brew_tea"),
                ("Ask the clouds about tomorrow", "向云打听明天的天气", "observe:watch sky"),
                ("Keep an honest diary of bad infusions", "老实记下泡坏的怪茶", "observe:write journal")],
    "shuyu": [("Prove the ninth koi exists", "证明第九条锦鲤存在", "count_koi"),
              ("Win the trust of the smallest koi", "赢得最小那条锦鲤的信任", "feed_koi"),
              ("Count something that is not a fish", "数点不是鱼的东西", "observe:collect pebble")],
    "moqian": [("Compile the Book of Garden Complaints", "编纂《花园怨言录》", "pin_note"),
               ("Finish the old almanac", "把那本旧历书读完", "observe:read"),
               ("Interview the cat for the chronicle", "为大事记采访那只猫", "pet_cat")],
    "fengling": [("Make the wind chime play a tune", "让风铃奏出一段小调", "repair_chime"),
                 ("Collect a pebble for every neighbor", "给每位邻居捡一颗石子", "observe:collect pebble"),
                 ("Sketch a better chime", "画一张新风铃的图纸", "observe:sketch")],
    "xingchi": [("Learn what Mochi knows", "搞清楚年糕知道什么", "pet_cat"),
                ("Chart the sky from the veranda", "在廊下画一张天象图", "observe:watch sky"),
                ("Catch up on lost sleep", "把欠的觉补回来", "observe:nap")],
}
GENERIC_PROJECTS = [("Find one thing nobody has noticed", "找到一件没人注意过的事", "observe:daydream"),
                    ("Share a cup with someone new", "和不熟的人喝一杯", "drink_tea"),
                    ("Leave the garden one good note", "给花园留一张像样的纸条", "pin_note")]
PROJECT_GOAL = 5
PROJECT_DAYS = 3


def new_project(resident_id: str, previous_title: str = "") -> tuple[str, str, str]:
    """The next project after `previous_title`, in rotation."""
    options = PROJECTS.get(resident_id, GENERIC_PROJECTS)
    titles = [p[0] for p in options]
    start = titles.index(previous_title) + 1 if previous_title in titles else 0
    return options[start % len(options)]


QUIRK_CHANCE = 0.2  # a quirk in every prompt turns into the only thing a small model talks about


RITUAL_RE = re.compile(r"(?:start_ritual|发起仪式)\s*[:：]\s*(.+)$", re.I)
