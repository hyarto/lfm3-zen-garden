"""
The world gets used to repetition, and residents have two simple needs.

habituate(): what doing the same thing again gets you ("the lines are already perfect").
offer():     which actions are on the menu, given thirst and boredom.
Pure Python, no model calls.
"""
import random

HABIT_WINDOW = 6  # own turns the world remembers
THIRSTY, NOT_THIRSTY, BORED = 0.7, 0.25, 0.7
THIRST_PER_TICK = 0.06
FUTILE = "futile_"

_DRY_POT = ("cold", "empty")
_COUNT_TWISTS = [
    ("This time you get eight; one of them was a leaf", "这回数出八条，有一条其实是落叶"),
    ("One koi stares back, and you lose count", "有条锦鲤盯着你看，你数乱了"),
    ("The count comes out different when read off the reflections", "照着倒影数，结果又不一样了"),
]


_ENCORE = {
    "rake_sand": ("You add one stray curl to the lines, on purpose this time", "你故意在沙纹上添了一道小弯"),
    "brew_tea": ("You top up the pot; now it smells faintly of something else", "你续了点水，茶味变得有点古怪"),
    "repair_chime": ("One more twist and the chime plays a new note", "再拧一下，风铃换了个音"),
}


def needs_world_repair(kind: str, state: dict) -> bool:
    """Something is actually wrong, so doing it (again) is real work."""
    return ((kind == "rake_sand" and state.get("sand") in ("footprinted", "rain_washed"))
            or (kind == "brew_tea" and state.get("tea_pot") in _DRY_POT)
            or (kind == "repair_chime" and state.get("chime") == "tangled"))


def habituate(kind: str, times: int, state: dict, thirst: float, zone_id: str,
              rng: random.Random) -> tuple[str, str, str]:
    """(result, en, zh): result is "ok", "twist" (works, but differently) or "futile"."""
    if kind == "drink_tea":
        if zone_id != "tea_pavilion":
            return "futile", "There is no tea here; it is at tea_pavilion", "这儿没有茶，茶在 tea_pavilion"
        if state.get("tea_pot") in _DRY_POT:
            return "futile", "The pot is cold; someone has to brew_tea first", "壶是凉的，得先 brew_tea"
        if thirst < NOT_THIRSTY:
            return "futile", "You are not thirsty; the cup sits untouched", "你根本不渴，茶杯原样放着"
        return "ok", "", ""
    if needs_world_repair(kind, state):
        return "ok", "", ""
    if kind == "feed_koi" and state.get("koi_fed"):
        return "futile", "The koi are full; the crumbs just float there", "锦鲤吃撑了，鱼食漂在水面没人理"
    if not times:
        return "ok", "", ""
    if times == 1 and kind in _ENCORE:  # once more still works, a little differently
        return ("twist", *_ENCORE[kind])
    if kind == "rake_sand":
        return "futile", "The sand lines are already perfect; the rake only hovers", "沙纹已经很完美了，耙子悬着下不去手"
    if kind == "brew_tea":
        return "futile", "The pot is still full and steaming; no room for more", "壶里还满着冒热气，再泡也装不下"
    if kind == "repair_chime":
        return "futile", "The chime already rings true; nothing left to tighten", "风铃音已经很准，没有可拧的了"
    if kind == "count_koi":
        if times == 1:
            return ("twist", *rng.choice(_COUNT_TWISTS))
        return "futile", "The koi slip under the bridge; nothing left to count", "锦鲤全躲到桥下，没得数了"
    if kind == "pet_cat":
        if times == 1:
            return "twist", "Mochi rolls over and swats your sleeve", "年糕翻个身，拍了一下你的袖子"
        return "futile", "Mochi has had enough and stalks off", "年糕摸烦了，甩甩尾巴走了"
    if times >= 2 and kind == "pin_note":
        return "futile", "No room left on the board between your own notes", "告示栏上全是你的纸条，钉不下了"
    if times >= 2 and kind.startswith("observe:"):
        return "futile", "Nothing new here; you have seen all of it", "看来看去就这些，没什么新鲜的了"
    return "ok", "", ""


def initial_needs(res_id: str) -> dict:
    # staggered so the whole garden does not get thirsty on the same tick
    return {"thirst": round(0.2 + (sum(map(ord, res_id)) % 5) * 0.08, 2), "boredom": 0.0}


def update_needs(needs: dict, kind: str, times: int, moved: bool) -> dict:
    thirst = min(1.0, needs["thirst"] + THIRST_PER_TICK)
    if kind == "drink_tea":
        thirst = 0.0
    boredom = needs["boredom"]
    if moved:
        boredom -= 0.35
    if kind.startswith(FUTILE):
        boredom += 0.3
    elif times:
        boredom += 0.15
    else:
        boredom -= 0.2
    return {"thirst": round(thirst, 2), "boredom": round(max(0.0, min(1.0, boredom)), 2)}


def offered_key(action_id: str) -> str:
    """The loop_score.action_key an offered action id would end up with."""
    base = action_id.split(":")[0]
    if base in ("rake_sand", "brew_tea", "drink_tea", "feed_koi", "count_koi", "repair_chime",
                "pet_cat", "pin_note", "start_ritual", "craft_tea", "craft_chime", "bind_book", "sweep_leaves"):
        return base
    return "observe:" + " ".join(base.split("_")[:2])


def offer(actions: list[tuple[str, str]], needs: dict, state: dict, recent_keys: set[str],
          rng: random.Random) -> list[tuple[str, str]]:
    """Filter and shuffle (id, zh_label) pairs."""
    out = list(dict((a[0].split(":")[0], a) for a in actions).values())  # one entry per verb
    if needs["thirst"] < NOT_THIRSTY or state.get("tea_pot") in _DRY_POT:
        out = [a for a in out if a[0] != "drink_tea"]
    if needs["boredom"] >= BORED:  # bored: what you just did is off the menu
        out = [a for a in out if offered_key(a[0]) not in recent_keys or
               needs_world_repair(offered_key(a[0]), state)]
    rng.shuffle(out)
    if needs["thirst"] >= THIRSTY:  # a small model favours what comes first
        first = "brew_tea" if state.get("tea_pot") in _DRY_POT else "drink_tea"
        out.sort(key=lambda a: a[0] != first)
    return out or [("wander", "出去走走")]


def hints(needs: dict, zone_id: str, destination: str, zh: bool, state: dict | None = None) -> list[str]:
    out = []
    if needs["thirst"] >= THIRSTY:
        if zone_id != "tea_pavilion":
            where = "，茶在 tea_pavilion" if zh else "; there is tea at tea_pavilion"
        elif (state or {}).get("tea_pot") in _DRY_POT:
            where = "，壶是凉的：ACTION 先写 brew_tea" if zh else "; the pot is cold: ACTION brew_tea first"
        else:
            where = "，热茶就在手边：ACTION 写 drink_tea" if zh else "; the tea here is hot: ACTION drink_tea"
        out.append(("你口渴了" if zh else "You are thirsty") + where)
    if needs["boredom"] >= BORED:
        out.append(f"你在这儿腻了，换件事做，或者 MOVE 去 {destination}" if zh else
                   f"You are bored of this. Do something different, or MOVE to {destination}")
    return out
