"""
Several maps: the garden, the town below the hill and the back mountain.

The zone -> map relation lives in code, so existing databases need no migration:
the new zones are simply upserted at start-up. x / y are anchors on the 880x540 canvas, as fractions.
"""

MAPS = [
    {"id": "garden", "name_en": "Zen Garden", "name_zh": "禅定花园", "icon": "🪨", "hub": "tea_pavilion"},
    {"id": "town", "name_en": "Foothill Town", "name_zh": "山下町", "icon": "🏮", "hub": "town_square"},
    {"id": "mountain", "name_en": "Back Mountain", "name_zh": "后山", "icon": "⛰️", "hub": "mountain_gate"},
]


def _zone(zid, en, zh, x, y, desc_en, desc_zh, state=None):
    return {"id": zid, "name_en": en, "name_zh": zh, "x": round(x / 880, 4), "y": round(y / 540, 4),
            "desc_en": desc_en, "desc_zh": desc_zh, "state": state or {}}


EXTRA_ZONES = [
    _zone("town_square", "Town Square", "町中集市", 440, 320,
          "A small market square with a well and a candy stall.", "有一口老井和一个糖糕摊的小集市。", {"stall": "open"}),
    _zone("tea_shop", "Town Tea Shop", "町茶铺", 190, 190,
          "A busy tea counter under a blue curtain.", "蓝布门帘下忙碌的茶水柜台。", {"backlog": 0}),
    _zone("fish_shop", "Fishmonger's", "鱼铺", 440, 145,
          "Barrels, scales and a ledger that never adds up.", "木桶、秤杆和一本永远对不上的账。", {"backlog": 0}),
    _zone("print_shop", "Woodblock Print Shop", "印书坊", 690, 195,
          "Carved blocks, wet ink and drying sheets.", "雕版、湿墨和晾着的书页。", {"backlog": 0}),
    _zone("workshop", "Carpenter's Workshop", "木工坊", 230, 420,
          "Sawdust, clamps and half-mended chairs.", "木屑、夹具和修到一半的椅子。", {"backlog": 0}),
    _zone("mountain_gate", "Mountain Gate", "山门", 420, 410,
          "An old wooden gate where the mountain path begins.", "山路起点的旧木山门。", {"path": "clear"}),
    _zone("stone_yard", "Stone Yard", "石料场", 200, 270,
          "Blocks of grey stone waiting for the chisel.", "等着开凿的青石料。", {"backlog": 0}),
    _zone("observatory", "Stargazing Terrace", "观星台", 640, 170,
          "A stone terrace with a brass sighting tube.", "立着铜制窥管的石台。", {"backlog": 0}),
    _zone("hot_spring", "Hidden Hot Spring", "山中温泉", 690, 390,
          "A steaming pool between rocks; the best place to do nothing.", "石间热气腾腾的小汤池，最适合什么都不干。",
          {"steam": "gentle"}),
]

# zone-appropriate actions for the new places: (english ids, chinese labels)
ZONE_ACTIONS = {
    "town_square": ("browse_stalls, buy_snack, draw_water", "逛摊子, 买糖糕, 打井水"),
    "tea_shop": ("taste_leaves, chat", "尝茶叶, 闲聊"),
    "fish_shop": ("watch_barrels, chat", "看鱼桶, 闲聊"),
    "print_shop": ("read_proofs, chat", "看校样, 闲聊"),
    "workshop": ("inspect_tools, chat", "看工具, 闲聊"),
    "mountain_gate": ("rest_on_step, listen_birds", "石阶上歇脚, 听鸟叫"),
    "stone_yard": ("study_stones, daydream", "相石, 发呆"),
    "observatory": ("watch_sky, daydream", "观天, 发呆"),
    "hot_spring": ("soak, nap", "泡汤, 打盹"),
}

_ZONE_MAP = {
    **{z: "town" for z in ("town_square", "tea_shop", "fish_shop", "print_shop", "workshop")},
    **{z: "mountain" for z in ("mountain_gate", "stone_yard", "observatory", "hot_spring")},
}


def map_of(zone_id: str) -> str:
    return _ZONE_MAP.get(zone_id, "garden")


def reachable(cur_zone: str, extra: tuple = ()) -> set:
    """Zones worth offering in a prompt: this map, one door into each other map, and `extra` (the workplace).
    Keeps the list short enough for a 2B model. The parser still accepts any zone id."""
    from_map = map_of(cur_zone)
    hubs = {m["hub"] for m in MAPS if m["id"] != from_map}
    return {"_here:" + from_map} | hubs | set(extra)


def offered_zones(zones: list, cur_zone: str, extra: tuple = ()) -> list:
    keep = reachable(cur_zone, extra)
    return [z for z in zones if map_of(z["id"]) == map_of(cur_zone) or z["id"] in keep]
