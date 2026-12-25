"""Rule-based (deterministic, EN + ZH) parser for spoken Gardener commands."""
import re

_WEATHER = [("sunshower", r"sunshower|sun shower|太阳雨"), ("rain", r"\brain(?:y)?\b|下雨|细雨"),
            ("mist", r"\bmist(?:y)?\b|\bfog(?:gy)?\b|起雾|薄雾"), ("starry", r"\bstar(?:s|ry)\b|星夜|星空"),
            ("clear", r"\b(?:clear|sunny)\b|放晴|晴天"), ("breeze", r"\b(?:breeze|windy?)\b|微风|起风")]


def _find_resident(text: str, residents: list[dict]):
    low = text.lower()
    for r in residents:
        if re.search(rf"\b{re.escape(r['name_en'].lower())}\b", low) or r["name_zh"] in text:
            return r
    return None


def _find_zone(text: str, zones: list[dict]) -> str:
    low = text.lower()
    for z in zones:
        words = [z["id"].replace("_", " "), z["name_en"].lower(), z["name_zh"], z["id"].split("_")[0]]
        if any(w in low for w in words):
            return z["id"]
    for word, zid in (("bridge", "koi_pond"), ("桥", "koi_pond"), ("kettle", "tea_pavilion")):
        if word in low:
            return zid
    return "tea_pavilion"


def parse_command(text: str, residents: list[dict], zones: list[dict]) -> list[dict]:
    """Split on 'and' / punctuation and map each clause to at most one action."""
    out = []
    clauses = re.split(r"\s+(?:and|then)\s+|[;；。]|然后|并且|，(?=告诉|让|敲|放|下)", text.strip())
    for c in (c.strip(" .,，") for c in clauses):
        if not c:
            continue
        tell = re.match(r"(?:please\s+)?(?:tell|whisper to|ask)\s+(\S+)\s+(?:that\s+|to\s+)?(.+)$", c, re.I) \
            or re.match(r"(?:告诉|跟|对)(.+?)(?:说|[:：，,])(.+)$", c)
        drop = re.search(r"(?:leave|drop|put|place)\s+(?:a|an|the)?\s*(.+?)\s+(?:at|on|in|by|near)\s+(?:the\s+)?(.+)$", c, re.I) \
            or re.search(r"在(.+?)(?:放下|放)(?:一[个封把只张本])?(.+)$", c)
        if tell and _find_resident(tell.group(1), residents):
            out.append({"type": "whisper", "resident_id": _find_resident(tell.group(1), residents)["id"],
                        "message": tell.group(2).strip()})
        elif drop:
            zh = c.find("在") >= 0 and re.search(r"[\u4e00-\u9fff]", c)
            name, place = (drop.group(2), drop.group(1)) if zh else (drop.group(1), drop.group(2))
            out.append({"type": "drop_item", "name": name.strip()[:60], "zone_id": _find_zone(place, zones)})
        elif re.search(r"\bbell\b|敲钟|钟声", c, re.I):
            out.append({"type": "bell"})
        elif re.search(r"\b(?:pause|stop time)\b|暂停", c, re.I):
            out.append({"type": "speed", "speed": "paused"})
        elif re.search(r"\b(?:resume|unpause)\b|继续", c, re.I):
            out.append({"type": "speed", "speed": "zen"})
        else:
            for weather, pat in _WEATHER:
                if re.search(pat, c, re.I):
                    out.append({"type": "weather", "weather": weather})
                    break
    return out
