"""
L3: what to take OUT of a looping resident's context. Telling a 2B model "don't repeat" does little,
so code decides what it gets to see.

level 1  one topic keeps coming back  -> hide context that mentions it (and the persona facet about it)
level 2  also same place / action     -> take the worn-out action off the menu
level 3  still stuck for STUCK turns  -> code walks them somewhere else
Pure Python, no model calls.
"""
import collections
import re

import loop_score

TOPIC_HOT = 0.55   # share of this turn's words already used recently
HOT_SHARE = 0.5    # a word is "hot" when it is in at least this share of recent turns
STUCK = 3          # consecutive looping turns before a forced move
FACET_TICKS = 3    # ticks a persona facet stays before rotating

# names of places and people are not topics
_PLACES = ("zen sand court koi pond bridge pine wind tea pavilion bamboo grove path old book cabin rain watching "
           "veranda wooden noticeboard outdoor gallery easel garden mochi cat shizhou chamian shuyu moqian "
           "fengling xingchi gardener")
IGNORE = loop_score.topic_words(_PLACES + " 花园 年糕 石舟 茶眠 数鱼 墨签 风铃 星迟 园丁")

# base temperament (no obsession in it) + facets shown one at a time
FACETS = {
    "shizhou": (("Dry, meticulous craftsman, proud and easily miffed.", "嘴硬心细、爱面子的老匠人。"), [
        ("You take pride in raked gravel lines and hate footprints in them.", "对枯山水沙纹很自豪，最恨被踩花。"),
        ("You secretly love compliments and fish for them sideways.", "被夸能暗爽半天，会拐弯抹角讨夸。"),
        ("You judge how stones, roofs and teacups are balanced.", "看石头、屋檐、茶杯都要评一评摆得正不正。"),
        ("Your knees ache before rain and you forecast it grumpily.", "一变天膝盖就酸，会没好气地预报下雨。")]),
    "chamian": (("Half-asleep, warm-hearted and easily delighted.", "总像没睡醒、心肠很软的人。"), [
        ("You brew eccentric infusions from pine needles, toasted rice or peel.", "爱拿松针、炒米、陈皮泡怪茶。"),
        ("You adore harmless gossip and ask who said what.", "特别爱听无伤大雅的八卦。"),
        ("You misplace things, above all your wooden ladle.", "老丢东西，尤其是木勺。"),
        ("You remember odd dreams from your naps and share them.", "爱讲打盹时做的怪梦。")]),
    "shuyu": (("Spacey, deadpan daydreamer with very dry humour.", "一本正经、爱走神的冷幽默人。"), [
        ("You calmly insist there are nine koi although others see seven.", "淡定坚持池里有九条锦鲤，虽然别人只看到七条。"),
        ("You turn small happenings into riddles.", "喜欢把小事编成谜语。"),
        ("You study reflections, ripples and shadows.", "爱盯着倒影、水纹和影子看。"),
        ("You worry politely about what the frogs are planning.", "一本正经地担心青蛙在密谋什么。")]),
    "moqian": (("Witty, slightly dramatic hermit.", "带点戏剧性的毒舌书呆子。"), [
        ("You prefer pinning terse notes and wry haiku to chatting.", "不爱寒暄，爱贴短纸条和怪俳句。"),
        ("You treat tiny incidents like grand history.", "总把芝麻小事写成史诗。"),
        ("You quote old almanacs, not always correctly.", "爱引旧历书，常常引错。"),
        ("You suspect every neighbour of hiding a footnote.", "怀疑每个邻居都藏着没写进书的注脚。")]),
    "fengling": (("Restless, enthusiastic and a bit clumsy.", "闲不住、热心、有点毛手毛脚。"), [
        ("You fix wind chimes and tune anything that rattles.", "热衷修风铃和一切叮当响的东西。"),
        ("You collect shiny pebbles and give them away.", "爱捡亮石子送人。"),
        ("You rush to poke anything strange before asking.", "见到怪东西先戳再问。"),
        ("You invent small gadgets and explain them too fast.", "爱发明小机关，讲解起来飞快。")]),
    "xingchi": (("Grumpy before noon, razor-sharp after dusk.", "上午有起床气，入夜精神抖擞。"), [
        ("Mochi the cat is your closest advisor.", "把三花猫年糕当军师。"),
        ("You notice small clues everyone else overlooks.", "总能发现别人漏掉的细节。"),
        ("You read the sky and clouds like a gossip column.", "把天象云彩当八卦专栏读。"),
        ("You complain about sunlight and long for a nap.", "嫌太阳刺眼，一心想补觉。")]),
}


def persona(res: dict, zh: bool, tick: int, hot: set) -> str:
    """One facet at a time, never one about the looped topic. Guests and edited profiles keep their own persona."""
    edited = res.get("persona_edited", 0) & (2 if zh else 1)  # residents.EDITED_ZH / EDITED_EN
    entry = None if edited else FACETS.get(res["id"])
    if not entry:
        return res["persona_zh" if zh else "persona_en"]
    base, facets = entry
    start = tick // FACET_TICKS + sum(map(ord, res["id"]))
    for i in range(len(facets)):
        facet = facets[(start + i) % len(facets)]
        if not mentions(facet[zh], hot):
            return base[zh] + ("" if zh else " ") + facet[zh]
    return base[zh]


def mentions(text: str, hot: set) -> bool:
    return bool(hot) and bool(loop_score.topic_words(text or "") & hot)


def assess(events_newest_first: list[dict]) -> dict:
    """{level, hot, action, score} for one resident, from their own recent events."""
    turns = loop_score.own_turns(events_newest_first)
    calm = {"level": 0, "hot": set(), "action": "", "score": 0.0}
    if len(turns) <= loop_score.MIN_HISTORY:
        return calm
    scores = []
    for i in range(min(STUCK, len(turns) - loop_score.MIN_HISTORY)):
        scores.append(loop_score.turn_score(turns[i], turns[i + 1: i + 1 + loop_score.WINDOW]))
    window = turns[:loop_score.WINDOW]
    counts = collections.Counter(w for t in window for w in loop_score._words(t))
    need = max(3, round(HOT_SHARE * len(window)))
    hot = {w for w, n in counts.items() if n >= need and w not in IGNORE and not re.fullmatch(r"\d+", w)}
    latest = scores[0]
    level = 0
    if latest["topic"] >= TOPIC_HOT and hot:
        level = 1
    if latest["score"] >= loop_score.THRESHOLD:
        level = 2
    if len(scores) == STUCK and all(s["score"] >= loop_score.THRESHOLD for s in scores):
        level = 3
    if not level:
        return {**calm, "score": latest["score"]}
    action = collections.Counter(loop_score.action_key(t) for t in window).most_common(1)[0][0]
    return {"level": level, "hot": hot, "action": action, "score": latest["score"]}
