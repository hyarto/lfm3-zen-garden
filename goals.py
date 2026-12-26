"""
Goals the Gardener gives a resident (目标 / 目的).

A goal is put into the resident's prompt every tick. It may be tied to an action or a place; then
code counts the progress and closes it. Without one it is open-ended and the Gardener closes it.
While a goal is active it stands in for the resident's own rotating project.
"""
import re

import world_rules
from residents import one_line

MAX_TITLE, MAX_PURPOSE, MAX_TARGET = 100, 100, 20
WALK_CHANCE = 0.35  # a 2B model often stays put, so code walks them to the goal now and then
VISIT = "visit"

# key -> (action id offered in the prompt, zone it needs ("" = see notes), zh label, en label)
# pet_cat happens wherever Mochi is, pin_note anywhere, visit in the zone the Gardener picks.
ACTIONS = {
    VISIT: ("", "", "去某个地方", "Go somewhere"),
    "rake_sand": ("rake_sand", "sand_court", "耙沙", "Rake the sand"),
    "brew_tea": ("brew_tea", "tea_pavilion", "泡茶", "Brew tea"),
    "drink_tea": ("drink_tea", "tea_pavilion", "喝茶", "Drink tea"),
    "feed_koi": ("feed_koi", "koi_pond", "喂鱼", "Feed the koi"),
    "count_koi": ("count_koi", "koi_pond", "数鱼", "Count the koi"),
    "repair_chime": ("repair_chime", "bamboo_path", "修风铃", "Repair the chime"),
    "pet_cat": ("pet_cat", "", "撸猫", "Pet Mochi"),
    "pin_note": ("pin_note:<short note>", "", "贴纸条", "Pin a note"),
    "collect_pebble": ("collect_pebble", "bamboo_path", "捡石子", "Collect pebbles"),
    "read": ("read", "book_hut", "看旧书", "Read old books"),
    "write_journal": ("write_journal", "book_hut", "写日记", "Write the journal"),
    "watch_sky": ("watch_sky", "rain_veranda", "观云", "Watch the sky"),
    "sketch": ("sketch", "gallery_easel", "写生", "Sketch"),
    "soak": ("soak", "hot_spring", "泡汤", "Soak in the hot spring"),
}
_EN_OBSERVE = {  # ways a free-form reply can name an action that has no action_type of its own
    "collect_pebble": r"collect\w*\b.*\bpebble|pebble.*\bcollect|捡石子",
    "read": r"\bread(?:s|ing)?\b|看旧书|读书",
    "write_journal": r"\bjournal\b|写日记",
    "watch_sky": r"\b(?:watch\w*|study\w*|observ\w*)\b.*\b(?:sky|clouds?|stars?|rain)\b|观云|观雨|观天",
    "sketch": r"\bsketch|写生",
    "soak": r"\bsoak|泡汤|泡温泉",
}


def options() -> list:
    return [{"id": k, "zone_id": v[1], "label_zh": v[2], "label_en": v[3]} for k, v in ACTIONS.items()]


class GoalMixin:
    def active_goal(self, res_id: str):
        rows = self.db.query("SELECT * FROM goals WHERE resident_id=? AND status='active'", (res_id,))
        return rows[0] if rows else None

    def goal_history(self, res_id: str, limit: int = 10) -> list:
        return self.db.query("SELECT * FROM goals WHERE resident_id=? ORDER BY id DESC LIMIT ?", (res_id, limit))

    def set_goal(self, res_id: str, title: str, purpose: str = "", action: str = "",
                 zone_id: str = "", target: int = 3) -> dict:
        """Give a resident a goal; an earlier unfinished one is dropped."""
        from garden_engine import sim_clock
        with self._step_lock:
            res = self.find_resident(res_id)
            title, purpose = one_line(title), one_line(purpose)
            if not title:
                raise ValueError("A goal needs a title")
            if len(title) > MAX_TITLE or len(purpose) > MAX_PURPOSE:
                raise ValueError(f"Goal and purpose are limited to {MAX_TITLE} characters")
            if action and action not in ACTIONS:
                raise ValueError("Unknown action")
            if action == VISIT:
                if zone_id not in {z["id"] for z in self.db.list_zones()}:
                    raise ValueError("Pick the place to go to")
                target = 1
            else:
                zone_id = ACTIONS[action][1] if action else ""
                target = max(1, min(MAX_TARGET, int(target))) if action else 0
            tick = int(self.db.get_kv("tick", 0))
            day = sim_clock(tick)[0]
            self._close_goal(res_id, "dropped", day)
            self.db.execute(
                "INSERT INTO goals(resident_id, title, purpose, action, zone_id, target, start_day) "
                "VALUES(?,?,?,?,?,?,?)", (res_id, title, purpose, action, zone_id, target, day))
            zh = self.db.get_kv("lang", "en") == "zh"
            why = (f"（为了{purpose}）" if zh else f" (so that: {purpose})") if purpose else ""
            self.db.add_memory(res_id, day, (f"园丁给了我一个目标：{title}{why}" if zh else
                                             f"The Gardener gave me a goal: {title}{why}"),
                               kind="goal", salience=0.9)
            self.version += 1
            return self.active_goal(res["id"])

    def finish_goal(self, res_id: str, status: str = "done") -> dict:
        """The Gardener marks the active goal done or drops it."""
        from garden_engine import sim_clock
        if status not in ("done", "dropped"):
            raise ValueError("status must be done or dropped")
        with self._step_lock:
            res = self.find_resident(res_id)
            goal = self.active_goal(res_id)
            if goal is None:
                raise ValueError("No active goal")
            tick = int(self.db.get_kv("tick", 0))
            day = sim_clock(tick)[0]
            if status == "done":
                self._celebrate_goal(res, goal, day, tick)
            self._close_goal(res_id, status, day)
            self.version += 1
            return self.goal_history(res_id, 1)[0]

    def _close_goal(self, res_id: str, status: str, day: int):
        self.db.execute("UPDATE goals SET status=?, end_day=? WHERE resident_id=? AND status='active'",
                        (status, day, res_id))

    def _celebrate_goal(self, res: dict, goal: dict, day: int, tick: int):
        zh = self.db.get_kv("lang", "en") == "zh"
        name = res["name_zh" if zh else "name_en"]
        self.db.add_notice(name, f"目标达成：{goal['title']}" if zh else f"Goal reached: {goal['title']}",
                           sim_day=day, tick=tick)
        self.db.add_memory(res["id"], day, f"我达成了目标：{goal['title']}" if zh else
                           f"I reached my goal: {goal['title']}", kind="milestone", salience=1.0)

    # ---- hooks used by the tick

    def _goal_prompt(self, res: dict, zh: bool) -> str:
        goal = self.active_goal(res["id"])
        if not goal:
            return ""
        line = (f"园丁交给你的目标（最优先）：{goal['title']}" if zh else
                f"Your goal from the Gardener (top priority): {goal['title']}")
        if goal["purpose"]:
            line += f"；目的：{goal['purpose']}" if zh else f". Why: {goal['purpose']}"
        action, zone = goal["action"], self._goal_zone(goal)
        if not action:
            return line + ("。让它影响你的想法、行动和说的话。" if zh else
                           ". Let it shape what you think, do and say.")
        line += f" ({goal['progress']}/{goal['target']})\n"
        step = ACTIONS[action][0]
        if zone and zone != res["zone_id"]:
            line += f"下一步：MOVE: {zone}" if zh else f"Next step: MOVE: {zone}"
            if step:
                line += f"，然后 {step}" if zh else f", then {step}"
        elif action == "drink_tea" and self._pot_is_cold():
            line += "下一步：壶是凉的，先 brew_tea" if zh else "Next step: the pot is cold, brew_tea first"
        elif step:
            line += f"下一步：ACTION: {step}" if zh else f"Next step: ACTION: {step}"
        return line

    def _pot_is_cold(self) -> bool:
        pot = next((z for z in self.db.list_zones() if z["id"] == "tea_pavilion"), None)
        return bool(pot) and pot["state"].get("tea_pot") in ("cold", "empty")

    def _goal_zone(self, goal: dict) -> str:
        """Where the next step happens ("" = right here)."""
        if goal["action"] == "pet_cat":
            return self.db.get_kv("cat_zone", "rain_veranda")
        return goal["zone_id"]

    def _goal_offer(self, res: dict, cur_zone: str, actions: list) -> list:
        """Keep the goal's action on the menu, first, whatever habit or boredom took off it."""
        goal = self.active_goal(res["id"])
        if not goal or goal["action"] in ("", VISIT) or self._goal_zone(goal) not in ("", cur_zone):
            return actions
        if goal["action"] == "drink_tea" and self._pot_is_cold():
            return actions
        step, _, zh_label, _ = ACTIONS[goal["action"]]
        verb = step.split(":")[0]
        label = step if ":" in step else f"{step}({zh_label})"
        return [(step, label)] + [a for a in actions if a[0].split(":")[0] != verb]

    def _goal_walk(self, res: dict, chosen_zone: str) -> str:
        """Sometimes walk a resident who chose to stay toward the goal."""
        goal = self.active_goal(res["id"])
        if not goal or not goal["action"] or chosen_zone != res["zone_id"]:
            return chosen_zone
        zone = self._goal_zone(goal)
        if zone and zone != res["zone_id"] and self.rng.random() < WALK_CHANCE:
            return zone
        return chosen_zone

    def _goal_wants(self, res_id: str, kind: str) -> bool:
        """The world does not get tired of an action that serves a goal."""
        goal = self.active_goal(res_id)
        return bool(goal) and goal["action"] == kind

    def _advance_goal(self, res: dict, act_type: str, detail: str, old_zone: str, new_zone: str,
                      day: int, tick: int):
        goal = self.active_goal(res["id"])
        if not goal or not goal["action"] or act_type.startswith(world_rules.FUTILE):
            return
        action = goal["action"]
        if action == VISIT:
            # already being there when the goal was set counts too
            hit = new_zone == goal["zone_id"]
        elif act_type == action or (action == "brew_tea" and act_type == "craft_tea") \
                or (action == "repair_chime" and act_type == "craft_chime"):
            hit = True
        else:
            hit = (action in _EN_OBSERVE and act_type == "observe" and new_zone == goal["zone_id"]
                   and re.search(_EN_OBSERVE[action], detail.replace("_", " "), re.I) is not None)
        if not hit:
            return
        done = goal["progress"] + 1
        self.db.execute("UPDATE goals SET progress=? WHERE id=?", (done, goal["id"]))
        if done >= goal["target"]:
            self._celebrate_goal(res, goal, day, tick)
            self._close_goal(res["id"], "done", day)
