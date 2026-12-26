"""
"Is this resident stuck?"  One score per turn from three signals over its previous WINDOW turns:

  place   share of those turns spent in the same zone
  action  share of those turns that did the same action
  topic   share of this turn's words (thought + say + action) already used in those turns
          (catches paraphrases, which line-to-line similarity misses)

Score 0 = all fresh, 1 = fully looping.  Pure Python, no model calls.
"""
import re

import maps
from agent_mind import tokens

WINDOW = 6
MIN_HISTORY = 3
W_PLACE, W_ACTION, W_TOPIC = 0.25, 0.35, 0.40
THRESHOLD = 0.6
_NOT_TURNS = ("reply", "whisper", "look_around", "find_clue", "solve_mystery",  # extra lines, not a world tick
              "work", "slack_off", "nap_on_job", "commute", "skip_work", "shift_report")  # shifts repeat by design


# zh mode: the model answers with the zh menu labels; give them the same key as the English ids
_ZH_ACTIONS = {
    "赏石": "admire stones", "发呆": "daydream", "观水": "watch ripples", "闲聊": "chat", "听竹风": "listen wind",
    "捡石子": "collect pebble", "看旧书": "read", "写日记": "write journal", "拨灯笼": "trim lantern",
    "观云": "watch sky", "观雨": "watch sky", "打盹": "nap", "伸懒腰": "stretch", "看画": "study picture",
    "评画": "critique", "写生": "sketch", "细看": "inspect", "读告示": "read notes",
}
# the town and mountain menus: take their labels from maps.py so a new place cannot be forgotten
for _en, _zh in maps.ZONE_ACTIONS.values():
    for _id, _label in zip(_en.split(", "), _zh.split(", ")):
        _ZH_ACTIONS.setdefault(_label, " ".join(_id.split("_")[:2]))


def stem(word: str) -> str:
    return re.sub(r"(?:ing|ed|es|s)$", "", word) if len(word) > 4 else word


def topic_words(text: str) -> set[str]:
    return {stem(w) for w in tokens(text)}


def _attempt(ev: dict) -> str:
    """What the resident tried; the world's "— nothing happened" reply is not their words."""
    return (ev.get("action_detail") or "").split(" — ")[0]


def action_key(ev: dict) -> str:
    kind = (ev.get("action_type") or "observe").removeprefix("futile_")  # trying again is still repeating
    if kind != "observe":
        return kind
    # free-form actions all land in "observe": tell them apart by their first words
    for label, english in _ZH_ACTIONS.items():
        if label in _attempt(ev):
            return "observe:" + english
    words = re.findall(r"[a-z]+|[\u4e00-\u9fff]{1,4}", _attempt(ev).lower().replace("_", " "))
    words = [w for w in words if w not in ("a", "an", "the", "at", "to", "my", "some")]
    return "observe:" + " ".join(words[:2])


def _words(ev: dict) -> set[str]:
    return topic_words(" ".join([ev.get("thought") or "", ev.get("say") or "", _attempt(ev)]))


def turn_score(turn: dict, previous: list[dict]) -> dict:
    """`previous` = this resident's earlier turns, any order; only the caller's window counts."""
    if not previous:
        return {"place": 0.0, "action": 0.0, "topic": 0.0, "score": 0.0}
    n = len(previous)
    place = sum(p.get("zone_id") == turn.get("zone_id") for p in previous) / n
    action = sum(action_key(p) == action_key(turn) for p in previous) / n
    mine = _words(turn)
    seen = set().union(*(_words(p) for p in previous))
    topic = len(mine & seen) / len(mine) if mine else 0.0
    return {"place": place, "action": action, "topic": topic,
            "score": W_PLACE * place + W_ACTION * action + W_TOPIC * topic}


def own_turns(events: list[dict]) -> list[dict]:
    return [e for e in events if e.get("action_type") not in _NOT_TURNS]


def current_loop(events_newest_first: list[dict]) -> dict:
    """Loop score of a resident's latest turn (used live by the engine)."""
    turns = own_turns(events_newest_first)[: WINDOW + 1]
    if len(turns) <= MIN_HISTORY:
        return {"place": 0.0, "action": 0.0, "topic": 0.0, "score": 0.0}
    return turn_score(turns[0], turns[1:])


def score_events(events: list[dict]) -> dict:
    """Whole-run report from events in oldest-first order."""
    by_res: dict[str, list[dict]] = {}
    for e in own_turns(events):
        by_res.setdefault(e["resident_id"], []).append(e)

    def mean(rows: list[dict], key: str) -> float:
        return round(sum(r[key] for r in rows) / len(rows), 3) if rows else 0.0

    everything, residents = [], {}
    for rid, turns in sorted(by_res.items()):
        rows = [turn_score(t, turns[max(0, i - WINDOW):i]) for i, t in enumerate(turns) if i >= MIN_HISTORY]
        everything += rows
        residents[rid] = {k: mean(rows, k) for k in ("score", "place", "action", "topic")}
    looping = sum(r["score"] >= THRESHOLD for r in everything)
    return {
        "loop_score": mean(everything, "score"),
        "loop_place": mean(everything, "place"),
        "loop_action": mean(everything, "action"),
        "loop_topic": mean(everything, "topic"),
        "looping_turn_ratio": round(looping / len(everything), 3) if everything else 0.0,
        "residents": residents,
    }
