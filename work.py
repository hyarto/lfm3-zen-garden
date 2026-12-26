"""
Jobs, shifts and what happens when you don't show up.

The model only chooses what to do (work / slack / nap / skip); code decides the consequences.
Everything above WorkMixin is pure Python and unit-tested without a model.
"""
import re

START_COINS, START_REP = 20, 60
WAGE, UPKEEP, TREAT_AT, TREAT_COST = 12, 6, 45, 15
PROBATION_REP, REHIRE_REP, SUSPEND_DAYS = 30, 35, 2
CATCH_CHANCE, CATCH_PENALTY = 0.25, 4
DILIGENT_SHARE = 0.5  # of a shift spent working; a small model rarely manages much more
STREAK_EVERY, STREAK_BONUS = 3, 8
# how often code plants the idea of shirking; the model still chooses
# on MiniCPM5-2B (zh) a tempted turn never chose work and a keen one nearly always did: this is the dial
BASE_TEMPTATION, TIRED_TEMPTATION, HUNGRY_TEMPTATION_CUT = 0.1, 0.3, 0.2
HOOKY_SPOTS = ("hot_spring", "town_square", "koi_pond", "tea_pavilion", "rain_veranda")
SHIFT_MARKS = ("WORK SHIFT", "现在是上工时间")  # every shift prompt carries one (tests, eval_work.py)

# id -> (what it means, en / zh). The ids are what the model has to answer with.
AT_POST = {
    "work": ("do the job properly: full pay", "认真干活：拿全工钱"),
    "slack_off": ("fool around and gossip: less pay, the boss may catch you", "摸鱼闲聊：扣工钱，可能被抓"),
    "nap": ("doze off on the job: most of your wage is lost", "偷懒打盹：工钱大半没了"),
}
AWAY = {
    "go_to_work": ("walk to your workplace and start the shift", "动身去上工"),
    "skip_work": ("send word that you are not coming: no pay, reputation drops a little", "请假不去：没工钱，口碑小降"),
    "play_hooky": ("say nothing and go have fun: no pay, reputation drops a lot", "翘班去玩：没工钱，口碑大降"),
}
# without this line a small model on MiniCPM5-2B picked nap about half the time
READY = ("You feel awake and want today's full wage.", "你今天精神不错，想把工钱挣足。")
TEMPTATIONS = {  # (at_post) -> lines code may slip into the prompt
    True: (("Your eyelids are heavy and a nap sounds wonderful.", "你眼皮直打架，特别想眯一会儿。"),
           ("You are bored of this job today and itching to gossip.", "今天干活特别没劲，你只想找人闲扯。")),
    False: (("You really do not feel like working today.", "你今天实在不想上班。"),
            ("Something far more fun than work is on your mind.", "你满脑子都是比上班好玩得多的事。")),
}

# start / end are whole hours of the sim clock; a resident has a shift on two days out of three.
JOBS = {  # lazy: how often the thought of shirking crosses this resident's mind
    "chamian": {"lazy": 0.35, "zone": "tea_shop", "start": 7, "end": 10, "offset": 1,
                "title_en": "tea server", "title_zh": "茶铺帮工", "boss_en": "Auntie Lu", "boss_zh": "陆掌柜",
                "verbs": r"\b(?:brew|serve|pour)\w*|泡茶|煮茶|端茶"},
    "shizhou": {"lazy": 0.1, "zone": "stone_yard", "start": 8, "end": 11, "offset": 0,
                "title_en": "stone cutter", "title_zh": "石料场石匠", "boss_en": "Foreman Qin", "boss_zh": "秦工头",
                "verbs": r"\b(?:carv|chisel|cut|hew|split)\w*|凿|开石"},
    "moqian": {"lazy": 0.15, "zone": "print_shop", "start": 9, "end": 12, "offset": 1,
               "title_en": "proofreader", "title_zh": "印书坊校对", "boss_en": "Master Gu", "boss_zh": "顾坊主",
               "verbs": r"\b(?:print|proofread|carv|ink)\w*|校对|印书|刻版"},
    "shuyu": {"lazy": 0.25, "zone": "fish_shop", "start": 13, "end": 16, "offset": 0,
              "title_en": "stock counter", "title_zh": "鱼铺记数员", "boss_en": "Boss He", "boss_zh": "何老板",
              "verbs": r"\b(?:count|weigh|sell)\w*|数鱼|记账|称鱼"},
    "fengling": {"lazy": 0.35, "zone": "workshop", "start": 13, "end": 16, "offset": 1,
                 "title_en": "apprentice carpenter", "title_zh": "木工坊学徒", "boss_en": "Old Ban", "boss_zh": "班师傅",
                 "verbs": r"\b(?:repair|saw|plane|build|fix|hammer)\w*|修|锯|刨"},
    "xingchi": {"lazy": 0.2, "zone": "observatory", "start": 20, "end": 23, "offset": 0,
                "title_en": "night star recorder", "title_zh": "观星台夜班记录员", "boss_en": "Elder Shen", "boss_zh": "沈监正",
                "verbs": r"\b(?:chart|record|observe|log)\w*|记星|观测|录星"},
}

VERDICTS = {  # reputation change, share of the wage, label
    "diligent": (6, 1.0, "worked hard", "勤恳"),
    "slacker": (-3, 0.6, "slacked", "摸鱼"),
    "lazy": (-8, 0.25, "dozed off", "偷懒"),
    "skipped": (-6, 0.0, "called it off", "请假没去"),
    "absent": (-14, 0.0, "never showed up", "旷工"),
}

# order matters: "skip_work" also contains "work", "go_to_work" too
_INTENTS = (
    ("truant", r"\bplay\w* hook[ey]+\b|翘班|旷工"),
    ("skip", r"\bskip\w* (?:the )?(?:work|shift)\b|\bcall\w* in sick\b|\bnot go\w* to work\b|请假|不去上[班工]|不上班"),
    ("slack", r"\bslack\w*|摸鱼|划水"),
    ("lazy", r"\b(?:nap|napping|laze|lazing|doze|dozing|sleep\w*)\b|偷懒|打盹|睡觉"),
    ("go", r"\b(?:go|head|walk|return|hurry)\w*(?: back)? to (?:my )?(?:work|shift)\b|去上[班工]|去干活"),
    ("work", r"\bwork(?:s|ed|ing)?\b|上工|干活|做工"),
)


def work_intent(action: str, job: dict | None = None) -> str:
    """'truant' | 'skip' | 'slack' | 'lazy' | 'go' | 'work' | '' for an ACTION line during a shift."""
    text = (action or "").replace("_", " ")
    for name, pattern in _INTENTS:
        if re.search(pattern, text, re.I):
            return name
    if job and re.search(job["verbs"], text, re.I):
        return "work"
    return ""


def is_work_day(res_id: str, day: int) -> bool:
    job = JOBS.get(res_id)
    return bool(job) and (day + job["offset"]) % 3 != 0


def initial_state() -> dict:
    return {"coins": START_COINS, "rep": START_REP, "streak": 0, "hungry": False, "suspended_until": 0,
            "shift": None, "holiday_day": 0, "urged_day": 0, "settled_day": 0, "last": None}


def new_shift(day: int) -> dict:
    return {"day": day, "work": 0, "slack": 0, "lazy": 0, "absent": 0, "travel": 0, "skipped": False, "truant": False,
            "caught": 0}


def judge(shift: dict) -> str:
    total = shift["work"] + shift["slack"] + shift["lazy"] + shift["absent"]
    if total and shift["work"] >= total * DILIGENT_SHARE:
        return "diligent"
    if shift["skipped"]:
        return "skipped"
    if shift["lazy"] and shift["lazy"] >= max(shift["slack"], shift["absent"]):
        return "lazy"
    if shift["work"] + shift["slack"] < max(1, total) / 3:
        return "absent"
    return "slacker"


def settle(state: dict, shift: dict, day: int) -> tuple[dict, dict]:
    """Pay and punish one finished shift. Returns (new_state, report)."""
    st = dict(state)
    verdict = judge(shift)
    rep_delta, share, _, _ = VERDICTS[verdict]
    total = shift["work"] + shift["slack"] + shift["lazy"] + shift["absent"]
    if verdict in ("slacker", "lazy") and total:  # hours actually worked are never paid below their share
        share = max(share, shift["work"] / total)
    pay = round(WAGE * share)
    probation = st["rep"] < PROBATION_REP
    if probation:
        pay //= 2
    st["streak"] = st["streak"] + 1 if verdict == "diligent" else 0
    bonus = STREAK_BONUS if st["streak"] and st["streak"] % STREAK_EVERY == 0 else 0
    st["coins"] += pay + bonus
    if pay:
        st["hungry"] = False
    st["rep"] = max(0, min(100, st["rep"] + rep_delta))
    fired = st["rep"] <= 0
    if fired:
        st["suspended_until"] = day + SUSPEND_DAYS + 1
        st["rep"] = REHIRE_REP
    report = {"day": shift["day"], "verdict": verdict, "pay": pay, "bonus": bonus, "rep": st["rep"],
              "rep_delta": rep_delta, "probation": probation, "suspended": fired,
              **{k: shift[k] for k in ("work", "slack", "lazy", "absent", "caught")}}
    st.update(last=report, shift=None, settled_day=shift["day"])
    return st, report


def daily_upkeep(state: dict) -> dict:
    """Food and lamp oil at midnight. No money means going hungry."""
    st = dict(state)
    st["hungry"] = st["coins"] < UPKEEP
    st["coins"] = max(0, st["coins"] - UPKEEP)
    return st


class WorkMixin:
    """Engine side: who is on shift, what their choice was, and settlement."""

    def work_state(self, res_id: str) -> dict:
        return {**initial_state(), **(self.db.get_kv(f"work:{res_id}") or {})}

    def _save_work(self, res_id: str, st: dict):
        self.db.set_kv(f"work:{res_id}", st)

    def duty(self, res_id: str, day: int, hh: int) -> str:
        """'' (no job) | 'on' | 'before' | 'off' | 'holiday' | 'suspended'"""
        job = JOBS.get(res_id)
        if not job:
            return ""
        st = self.work_state(res_id)
        if day < st["suspended_until"]:
            return "suspended"
        if st["holiday_day"] == day:
            return "holiday"
        if not is_work_day(res_id, day) or hh >= job["end"] or st["settled_day"] == day:
            return "off"
        return "on" if hh >= job["start"] else "before"

    def _work_offers(self, res: dict, day: int, hh: int) -> tuple[list, bool]:
        """(menu entries, replace_menu) for the prompt."""
        if self.duty(res["id"], day, hh) != "on":
            return [], False
        job = JOBS[res["id"]]
        if res["zone_id"] == job["zone"]:
            return [("work", "work(认真干活)"), ("slack_off", "slack_off(摸鱼)"), ("nap", "nap(偷懒打盹)")], True
        shift = self.work_state(res["id"]).get("shift")
        if shift and (shift["skipped"] or shift.get("truant")):
            return [], False
        return [("go_to_work", "go_to_work(去上工)"), ("skip_work", "skip_work(请假不去)")], False

    def _work_context(self, res: dict, day: int, hh: int, zones_map: dict, zh: bool) -> list[str]:
        job = JOBS.get(res["id"])
        if not job:
            return []
        st, duty = self.work_state(res["id"]), self.duty(res["id"], day, hh)
        place = zones_map[job["zone"]]["name_zh" if zh else "name_en"]
        when = f"{job['start']:02d}:00-{job['end']:02d}:00"
        out = []
        if st["hungry"]:
            out.append("你没钱吃饭，肚子饿得慌。" if zh else "You had no money for food and you are hungry.")
        if float(res.get("energy", 0.8)) < 0.4:
            out.append("你累坏了，很想歇一歇。" if zh else "You are worn out and want to rest.")
        if duty == "suspended":
            out.append(f"你被{job['boss_zh']}停工几天，不用上班。" if zh else
                       f"{job['boss_en']} has suspended you for a few days.")
        elif duty == "before" and hh >= job["start"] - 2:
            out.append(f"今天 {when} 要去{place}上工。" if zh else f"You have a shift today {when} at {place}.")
        elif duty == "on":
            money = (f"钱袋 {st['coins']} 文，口碑 {st['rep']}/100" if zh else
                     f"You have {st['coins']} coins, reputation {st['rep']}/100")
            head = (f"现在是上工时间（{when}）：你在{place}（{job['zone']}）当{job['title_zh']}。{money}。" if zh else
                    f"WORK SHIFT now ({when}): you are the {job['title_en']} at {place} ({job['zone']}). {money}.")
            if res["zone_id"] == job["zone"]:
                head += (" ACTION 选 work（拿全工钱）、slack_off（摸鱼，扣钱，可能被抓）或 nap（能歇口气，扣得更多）。" if zh else
                         " ACTION: work (full pay), slack_off (less pay, may get caught) or nap (rest, pay docked).")
            elif st["shift"] and st["shift"].get("truant"):
                head = "你今天翘班了，可别让掌柜撞见。" if zh else "You are playing hooky today; better not run into your boss."
            elif not (st["shift"] and st["shift"]["skipped"]):
                head += (" 你还没到岗：ACTION 写 go_to_work；也可以 skip_work（没工钱、掉口碑，但今天自由）。" if zh else
                         " You are not there: ACTION go_to_work, or skip_work (no pay, reputation drops, but you are free).")
            else:
                head = "你今天请假了，心里有点虚。" if zh else "You called off today's shift and feel a bit guilty."
            out.append(head)
            if st["urged_day"] == day:
                out.append("园丁催你快去上工。" if zh else "The Gardener is urging you to get to work.")
        return out

    def shift_prompt(self, res: dict, persona: str, day: int, t_str: str, zones_map: dict,
                     others: list[str], zh: bool) -> str | None:
        """A short closed-choice prompt for the turns where the job is the question. Buried in the
        full garden prompt a small model mostly ignored its shift. None = use the normal prompt."""
        hh = int(t_str[:2])
        if self.duty(res["id"], day, hh) != "on":
            return None
        job, st = JOBS[res["id"]], self.work_state(res["id"])
        shift = st["shift"] if st["shift"] and st["shift"]["day"] == day else None
        at_post = res["zone_id"] == job["zone"]
        if not at_post and shift and (shift["skipped"] or shift.get("truant")):
            return None  # already decided: they are living their day off
        energy = float(res.get("energy", 0.8))
        last, memory = st["last"], ""
        if last:  # consequences come back to the resident the next time they choose
            label, paid = VERDICTS[last["verdict"]][3 if zh else 2], last["pay"] + last["bonus"]
            memory = f"上一班你{label}，拿了 {paid} 文。" if zh else f"Last shift you {label} and got {paid} coins."
        urged = st["urged_day"] == day
        chance = BASE_TEMPTATION + job["lazy"] + (TIRED_TEMPTATION if energy < 0.5 else 0) - (HUNGRY_TEMPTATION_CUT if st["hungry"] else 0)
        mood = []
        if st["hungry"]:
            mood.append("你没钱吃饭，很需要这份工钱。" if zh else "You are hungry and badly need this wage.")
        if energy < 0.4:
            mood.append("你累坏了。" if zh else "You are worn out.")
        if urged:
            mood.append("园丁正盯着你，催你好好上工。" if zh else "The Gardener is watching and urging you to work.")
        elif self.rng.random() < chance:
            mood.append(self.rng.choice(TEMPTATIONS[at_post])[1 if zh else 0])
        elif energy >= 0.4:
            mood.append(READY[1 if zh else 0])
        options = list((AT_POST if at_post else AWAY).items())
        self.rng.shuffle(options)  # small models favour whatever is listed first
        menu = "\n".join(f"- {k} = {v[1 if zh else 0]}" for k, v in options)
        ids = (" / " if zh else " or ").join(k for k, _ in options)
        here = zones_map[res["zone_id"]]["name_zh" if zh else "name_en"]
        place = zones_map[job["zone"]]["name_zh" if zh else "name_en"]
        when = f"{job['start']:02d}:00-{job['end']:02d}:00"
        if zh:
            return (f"你是{res['name_zh']}（{res['role_zh']}）。性格：{persona}\n"
                    f"第{day}天 {t_str}，你在{here}。\n"
                    f"现在是上工时间（{when}）：你在{place}（{job['zone']}）当{job['title_zh']}，掌柜是{job['boss_zh']}。"
                    f"钱袋 {st['coins']} 文，口碑 {st['rep']}/100。\n"
                    + (f"身边的人：{'、'.join(others)}\n" if others else "")
                    + (memory + "\n" if memory else "")
                    + ("".join(mood) + "\n" if mood else "")
                    + f"ACTION 只能从下面选一个：\n{menu}\n"
                    "按你的性格和此刻心情决定。只输出 3 行：\n"
                    "THOUGHT: <一句关于这个决定的心里话>\n"
                    f"ACTION: <{ids}>\n"
                    "SAY: <一句中文短话，或 SILENT>")
        return (f"You are {res['name_en']} ({res['role_en']}). Personality: {persona}\n"
                f"Day {day}, {t_str}. You are at {here}.\n"
                f"WORK SHIFT ({when}): you are the {job['title_en']} at {place} ({job['zone']}), your boss is "
                f"{job['boss_en']}. You have {st['coins']} coins, reputation {st['rep']}/100.\n"
                + (f"With you: {', '.join(others)}\n" if others else "")
                + (memory + "\n" if memory else "")
                + (" ".join(mood) + "\n" if mood else "")
                + f"ACTION must be exactly one of:\n{menu}\n"
                "Decide from your personality and how you feel right now. Reply in EXACTLY 3 lines:\n"
                "THOUGHT: <1 short private thought about this choice>\n"
                f"ACTION: <{ids}>\n"
                "SAY: <1 short spoken line, or SILENT>")

    def _plan_work(self, res: dict, parsed: dict, day: int, hh: int) -> str:
        """Decide this tick's shift choice before anything moves. May redirect parsed['target_zone'].
        Returns 'work'|'slack'|'lazy'|'absent'|'travel'|'skip', or '' when not on shift."""
        if self.duty(res["id"], day, hh) != "on":
            return ""
        job = JOBS[res["id"]]
        intent = work_intent(parsed["action"], job)
        shift = self.work_state(res["id"]).get("shift")
        skipped = bool(shift and shift["skipped"])
        at_post = res["zone_id"] == job["zone"]
        if intent == "truant" and not at_post:  # walk off somewhere fun, away from the workplace
            parsed["target_zone"] = self.rng.choice([z for z in HOOKY_SPOTS if z != res["zone_id"]])
            return "truant"
        if intent == "skip" and not skipped:
            if at_post:
                parsed["target_zone"] = self._somewhere_new(res, {"town_square", "tea_pavilion", "hot_spring"})
            return "skip"
        # 2B often says "work" and fills MOVE with somewhere else: the stated choice wins
        meant = intent in ("work", "slack") and (
            at_post or intent == "slack" or re.search(r"\bwork|上工|干活", parsed["action"], re.I))
        if intent == "go" or (meant and not skipped) or (meant and at_post):
            parsed["target_zone"] = job["zone"]
            if not at_post:
                return "travel"
            return "slack" if intent == "slack" else "work"
        if parsed["target_zone"] != job["zone"]:
            return "lazy" if intent == "lazy" else "absent"
        if not at_post:
            return "travel"  # walking in: the choice starts next tick
        return intent if intent in ("work", "lazy") else "slack"

    def _apply_work(self, res: dict, choice: str, action: str, day: int, tick: int, zh: bool):
        """Record the choice. Returns (action_type, detail, mood) for work actions, or None to run
        the normal action resolver (the resident is elsewhere doing their own thing)."""
        job, st = JOBS[res["id"]], self.work_state(res["id"])
        shift = st["shift"] if st["shift"] and st["shift"]["day"] == day else new_shift(day)
        boss = job["boss_zh" if zh else "boss_en"]
        out = None
        if choice in ("work", "slack") or (choice == "lazy" and res["zone_id"] == job["zone"]) or choice == "travel":
            shift["skipped"] = shift["truant"] = False  # they turned up after all
        if choice == "skip":
            shift["skipped"] = True
            shift["absent"] += 1
            out = ("skip_work", "请假，今天不去上工" if zh else "called off today's shift", "carefree")
        elif choice == "truant":
            shift["truant"] = True
            shift["absent"] += 1
            out = ("play_hooky", "翘班溜出去玩了" if zh else "played hooky", "carefree")
        elif choice == "travel":
            shift["travel"] += 1
            if shift["travel"] > 2:  # dawdling on the road
                shift["absent"] += 1
            out = ("commute", "赶去上工" if zh else "hurried off to work", "busy")
        elif choice == "work":
            shift["work"] += 1
            title = job["title_zh" if zh else "title_en"]
            out = ("work", f"认真做着{title}的活" if zh else f"worked steadily as {title}", "focused")
        elif choice in ("slack", "lazy"):
            shift[choice] += 1
            kind, mood = ("slack_off", "amused") if choice == "slack" else ("nap_on_job", "drowsy")
            if choice == "slack":
                what = (action or "").replace("_", " ").strip()[:60]
                if re.fullmatch(r"(?:slack(?:ed|ing)?(?: off)?|摸鱼)?(?:[(（]摸鱼[)）])?", what, re.I):
                    detail = "摸鱼" if zh else "slacked off"  # just the menu id: nothing more to say
                else:
                    detail = f"摸鱼：{what}" if zh else f"slacked off: {what}"
            else:
                detail = "躲起来打了个盹" if zh else "sneaked a nap"
            if res["zone_id"] == job["zone"] and self.rng.random() < CATCH_CHANCE:
                shift["caught"] += 1
                st["rep"] = max(0, st["rep"] - CATCH_PENALTY)
                detail += f"，被{boss}逮个正着" if zh else f" and {boss} caught it"
                mood = "sheepish"
                self.db.add_memory(res["id"], day, f"我偷闲时被{boss}抓到了。" if zh else
                                   f"{boss} caught me slacking.", kind="episode", salience=0.8)
            out = (kind, detail, mood)
        else:  # absent / lazy away from the post: the life they chose instead still happens
            shift["lazy" if choice == "lazy" else "absent"] += 1
        st["shift"] = shift
        self._save_work(res["id"], st)
        return out

    def _settle_shifts(self, residents: list[dict], zones_map: dict, day: int, hh: int, tick: int, lang: str) -> list[dict]:
        zh, events = lang == "zh", []
        for res in residents:
            job = JOBS.get(res["id"])
            st = self.work_state(res["id"]) if job else None
            shift = st and st["shift"]
            if not shift or (day == shift["day"] and hh < job["end"]):
                continue
            st, rep = settle(st, shift, day)
            name = res["name_zh" if zh else "name_en"]
            boss = job["boss_zh" if zh else "boss_en"]
            label = VERDICTS[rep["verdict"]][3 if zh else 2]
            coins = rep["pay"] + rep["bonus"]
            line = (f"下工结算：{label}，工钱 {coins} 文，口碑 {rep['rep']}" if zh else
                    f"shift over: {label}, paid {coins} coins, reputation {rep['rep']}")
            if rep["bonus"]:
                line += "（连续勤恳奖）" if zh else " (streak bonus)"
            if rep["suspended"]:
                line += "；被停工两天" if zh else "; suspended for two days"
                self.db.add_notice(boss, f"{name}暂时不用来了。" if zh else f"{name} need not come in for two days.",
                                   sim_day=day, tick=tick)
            elif rep["verdict"] == "absent":
                self.db.add_notice(boss, f"{name}今天没来上工！" if zh else f"{name} never showed up for work today!",
                                   sim_day=day, tick=tick)
            mood = {"diligent": "proud", "slacker": "amused", "lazy": "drowsy",
                    "skipped": "carefree", "absent": "uneasy"}[rep["verdict"]]
            if st["coins"] >= TREAT_AT:
                st["coins"] -= TREAT_COST
                line += "；顺手买了包桂花糕" if zh else "; bought a box of osmanthus cakes"
                mood = "happy"
                # one box per shop: uneaten ones piling up would push clues out of the prompt's item list
                if not any(i["name"] in ("桂花糕", "Osmanthus Cakes") and i["zone_id"] == job["zone"]
                           and not i["holder_id"] for i in self.db.list_items()):
                    self.db.add_item("桂花糕" if zh else "Osmanthus Cakes",
                                     f"{name}领工钱后买的点心。" if zh else f"A treat {name} bought with wages.",
                                     zone_id=job["zone"], origin="garden", tick=tick)
            self._save_work(res["id"], st)

            zone = zones_map[job["zone"]]
            state = dict(zone["state"])
            step = -1 if rep["verdict"] == "diligent" else 0 if rep["verdict"] == "slacker" else 1
            state["backlog"] = max(0, min(5, int(state.get("backlog", 0)) + step))
            zone["state"] = state
            self.db.update_zone_state(job["zone"], state)

            self.db.execute(
                "INSERT INTO work_log(sim_day, resident_id, verdict, pay, rep, work, slack, lazy, absent) "
                "VALUES(?,?,?,?,?,?,?,?,?)",
                (shift["day"], res["id"], rep["verdict"], coins, rep["rep"],
                 rep["work"], rep["slack"], rep["lazy"], rep["absent"]))
            self.db.add_memory(res["id"], day, (f"第{shift['day']}天上工：{label}，拿了{coins}文。" if zh else
                                                f"Day {shift['day']} shift: I {label}, earned {coins} coins."),
                               kind="episode", salience=0.65)
            ev = {"tick": tick, "sim_day": day, "sim_time": f"{hh:02d}:00", "weather": self.db.get_kv("weather", "breeze"),
                  "zone_id": res["zone_id"], "resident_id": res["id"], "resident_name": name, "thought": "",
                  "moved_from": "", "moved_to": "", "action_type": "shift_report", "action_detail": line,
                  "say": "", "vision_used": False}
            self.db.add_event(ev)
            res["mood"] = mood
            events.append(ev)
        return events

    def _midnight_upkeep(self, residents: list[dict], day: int):
        if self.db.get_kv("upkeep_day") == day:  # a failed tick is retried: charge once
            return
        self.db.set_kv("upkeep_day", day)
        for res in residents:
            if res["id"] in JOBS:
                self._save_work(res["id"], daily_upkeep(self.work_state(res["id"])))

    def gardener_work_order(self, res_id: str, order: str) -> dict:
        """'urge' | 'holiday' | 'bonus'"""
        if res_id not in JOBS:
            raise ValueError("That resident has no job")
        with self._step_lock:
            from garden_engine import sim_clock  # late: the engine imports this module
            day = sim_clock(int(self.db.get_kv("tick", 0)) + 1)[0]
            st = self.work_state(res_id)
            if order == "urge":
                st["urged_day"] = day
                if st["shift"]:  # called off or playing hooky: either way the question is open again
                    st["shift"]["skipped"] = st["shift"]["truant"] = False
            elif order == "holiday":
                st["holiday_day"], st["shift"] = day, None
            elif order == "bonus":
                st["coins"] += 10
                st["hungry"] = False
            else:
                raise ValueError("order must be urge, holiday or bonus")
            self._save_work(res_id, st)
        self.version += 1
        return st

    def work_snapshot(self, day: int, hh: int) -> dict:
        out = {}
        for res_id, job in JOBS.items():
            st = self.work_state(res_id)
            out[res_id] = {**{k: job[k] for k in ("zone", "start", "end", "title_en", "title_zh", "boss_en", "boss_zh")},
                           "duty": self.duty(res_id, day, hh),
                           **{k: st[k] for k in ("coins", "rep", "streak", "hungry", "shift", "last")}}
        return out
