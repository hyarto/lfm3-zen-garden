"""
Clickable scenery. The Gardener pokes something on a map; code decides what the world does about it:
residents in that zone notice it on their next turn (the micro-event line), some objects drop a thing that
can be picked up, some change zone state. No new resident actions, so the 2B prompt does not grow.

Positions and art live in static/props.js; the ids must match (tests/test_props.py checks it).
"""

# id: (zone ("" = heard everywhere), name_zh, name_en, line_zh, line_en, effect)
# effect: None | ("item", name, description) | ("zone", zone_id, key, value) | ("bell",)
_PINE = ("item", "Pine Needles", "A fragrant handful shaken down from the pavilion's pine.")
_TWIG = ("item", "Bamboo Twig", "A straight dry twig, just the length of a chime bar.")

PROPS = {
    # ---- zen garden
    "g_bell": ("", "梵钟", "Bronze bell", "园角的梵钟当——地响了一声。", "The bronze bell in the corner booms once.", ("bell",)),
    "g_shishi": ("tea_pavilion", "惊鹿", "Deer scarer", "竹筒惊鹿“嗒”地敲在石头上。", "The bamboo deer scarer clacks against its stone.", None),
    "g_tsukubai": ("tea_pavilion", "蹲踞水钵", "Stone water basin", "石水钵里荡开一圈圈水纹，木勺碰得轻响。", "Water ripples in the stone basin; the ladle knocks softly.", None),
    "g_pine": ("tea_pavilion", "老松", "Old pine", "老松摇了摇，松针簌簌落在茶亭边。", "The old pine shivers and drops needles by the pavilion.", _PINE),
    "g_incense": ("tea_pavilion", "香炉", "Incense burner", "铜香炉里升起一缕檀香。", "A thread of sandalwood rises from the bronze burner.", None),
    "g_lantern": ("bamboo_path", "石灯笼", "Stone lantern", "竹林边的石灯笼被人点了一下。", "Someone trims the stone lantern beside the bamboo.", None),
    "g_bamboo": ("bamboo_path", "细竹丛", "Young bamboo", "一丛细竹哗啦作响，落下一根干竹枝。", "A clump of young bamboo rustles and sheds a dry twig.", _TWIG),
    "g_fox": ("bamboo_path", "狐仙小祠", "Fox shrine", "小祠前的铃铛响了，石狐狸好像眨了下眼。", "The little shrine bell jingles; the stone fox seems to blink.", None),
    "g_frog": ("koi_pond", "石上青蛙", "Frog", "一只青蛙扑通跳进了锦鲤池。", "A frog plops into the koi pond.", None),
    "g_turtle": ("koi_pond", "晒背的龟", "Sunning turtle", "晒太阳的老龟慢吞吞地伸出了脖子。", "The old turtle slowly stretches out its neck.", None),
    "g_fishfood": ("koi_pond", "鱼食匣", "Fish food box", "一把鱼食撒进池里，锦鲤全挤了过来。", "A pinch of food hits the water and the koi crowd in.", ("zone", "koi_pond", "koi_fed", True)),
    "g_go": ("book_hut", "石桌棋盘", "Go table", "石桌上“啪”地多了一枚棋子，不知是谁下的。", "A new stone clicks onto the go board. Whose move was that?", None),
    "g_bonsai": ("book_hut", "盆景架", "Bonsai shelf", "有人给盆景剪下一小枝。", "Someone snips a tiny branch off a bonsai.", None),
    "g_catbowl": ("rain_veranda", "猫饭碗", "Cat bowl", "猫饭碗叮当一响，麻糬竖起了耳朵。", "The cat bowl clinks and Mochi's ears go up.", None),
    "g_plum": ("rain_veranda", "柿子树", "Persimmon tree", "柿子树晃了晃，掉下一个熟柿子。", "The persimmon tree sways and drops a ripe fruit.", ("item", "Ripe Persimmon", "Soft, orange and a little bruised from the fall.")),
    "g_mushroom": ("rain_veranda", "蘑菇圈", "Mushroom ring", "苔地上的蘑菇圈里冒出一朵圆滚滚的菇。", "A plump mushroom turns up in the ring on the moss.", ("item", "Round Mushroom", "Speckled, round and smelling of rain.")),
    "mochi": ("", "麻糬", "Mochi", "麻糬被摸了摸头，打起了呼噜。", "Mochi gets a head scratch and starts to purr.", None),
    # ---- foothill town
    "t_well": ("town_square", "老井", "Old well", "井里的木桶咚地一声打上了水。", "The bucket thumps up from the old well, brimming.", None),
    "t_candy": ("town_square", "糖糕摊", "Candy stall", "糖糕摊掀开蒸笼，甜味飘满了集市。", "The candy stall lifts its steamer; the square smells sweet.", ("item", "Sweet Rice Cake", "Still warm from the stall's steamer.")),
    "t_drum": ("town_square", "更鼓", "Watch drum", "更鼓咚咚咚敲了三下。", "The watch drum booms three times.", None),
    "t_tanuki": ("tea_shop", "招福狸", "Lucky tanuki", "茶铺门口的招福狸被拍了拍肚皮。", "Someone pats the lucky tanuki's belly outside the tea shop.", None),
    "t_mail": ("print_shop", "信筒", "Post box", "印书坊旁的红信筒里落进一封没署名的信。", "An unsigned letter drops into the red post box.", ("item", "Unsigned Letter", "It says only: 'The ninth one is real.'")),
    "t_chime": ("fish_shop", "风铃车", "Chime cart", "风铃车上几十只风铃一齐叮当作响。", "Dozens of chimes on the peddler's cart ring at once.", None),
    "t_dog": ("workshop", "黄狗", "Yellow dog", "木工坊门口的黄狗醒了，汪了两声。", "The yellow dog outside the workshop wakes and barks twice.", None),
    "t_hens": ("workshop", "母鸡", "Hens", "母鸡们咯咯叫着扑腾起来。", "The hens flap and cluck.", ("item", "Brown Egg", "Warm, freckled, slightly indignant.")),
    "t_veg": ("workshop", "菜畦", "Vegetable plot", "菜畦里拔出一根胖萝卜。", "A fat radish comes up from the vegetable plot.", ("item", "Fat Radish", "Muddy, crisp and very pleased with itself.")),
    "t_mill": ("town_square", "水车", "Water mill", "水车忽然转得飞快，水花溅了一地。", "The water wheel suddenly spins fast and throws spray.", None),
    "t_cart": ("town_square", "菜担车", "Produce cart", "货车上滚下一只青梨。", "A green pear rolls off the produce cart.", ("item", "Green Pear", "Crisp, with one leaf still on.")),
    "t_sign": ("town_square", "路牌", "Signpost", "路牌吱呀转了半圈，指向一个没人听过的地方。", "The signpost creaks half round and points somewhere nobody has heard of.", None),
    "t_roofcat": ("workshop", "屋顶的猫", "Roof cat", "屋顶上的黑猫伸了个懒腰，碰落一片瓦灰。", "The black cat on the roof stretches and dusts everyone below.", None),
    "t_boat": ("print_shop", "乌篷船", "Canal boat", "河里的乌篷船晃了晃，鸭子嘎嘎让开。", "The canal boat rocks and the ducks quack out of the way.", None),
    # ---- back mountain
    "m_rope": ("mountain_gate", "山门铃绳", "Gate bell", "有人摇了山门的铃绳，铃声顺着山路滚下去。", "Someone shakes the gate bell; it rolls down the mountain path.", None),
    "m_fire": ("mountain_gate", "樵夫火堆", "Woodcutter's fire", "添了根柴，火堆噼啪窜高，水壶咕嘟响了。", "A new log: the fire leaps and the kettle starts to bubble.", None),
    "m_deer": ("mountain_gate", "梅花鹿", "Deer", "梅花鹿抬起头，湿鼻子凑了过来。", "The deer lifts its head and offers a wet nose.", None),
    "m_rabbit": ("stone_yard", "野兔", "Rabbit", "野兔蹿了出去，惊起一片草叶。", "A rabbit bolts, scattering grass.", None),
    "m_crystal": ("stone_yard", "晶石", "Crystal outcrop", "石料场边的晶石敲出清亮的一声。", "The crystal by the stone yard rings clear when tapped.", ("item", "Cloudy Crystal", "A thumb of quartz with a cloud trapped inside.")),
    "m_scope": ("observatory", "铜窥管", "Brass telescope", "铜窥管吱呀转向天边，镜片里闪了一下。", "The brass tube creaks toward the horizon; something glints.", None),
    "m_monkey": ("hot_spring", "泡汤的猴子", "Bathing monkey", "泡汤的猴子朝岸上泼了一捧水。", "The bathing monkey flings water at the bank.", None),
    "m_egg": ("hot_spring", "温泉蛋篮", "Onsen egg basket", "温泉里的蛋篮提起来了，蛋刚刚好。", "The egg basket comes out of the spring, done just right.", ("item", "Onsen Egg", "Silky inside, still steaming.")),
    "m_jizo": ("hot_spring", "地藏石像", "Jizo statues", "有人给地藏石像系好了红围兜。", "Someone straightens the jizo statues' red bibs.", None),
    "m_shroom": ("mountain_gate", "山菌", "Wild mushrooms", "松根下采到一朵山菌。", "A wild mushroom is found under the pine roots.", ("item", "Wild Mushroom", "Brown cap, smells of pine resin.")),
    "m_fisher": ("hot_spring", "溪边钓翁", "Old fisher", "溪边钓翁猛地一提竿，钓起一块圆石头。", "The old fisher yanks his rod and lands a round stone.", ("item", "Stream Pebble", "Smooth, striped, still wet from the creek.")),
    "m_owl": ("stone_yard", "猫头鹰", "Owl", "木桩上的猫头鹰歪过头，咕——地叫了一声。", "The owl on the post tilts its head and hoots.", None),
    "m_cairn": ("mountain_gate", "石塔", "Stone cairn", "有人往石堆上又添了一块，居然没倒。", "Someone adds a stone to the cairn. It holds.", None),
    "m_falls": ("", "飞瀑", "Waterfall", "瀑布忽然轰鸣，水雾里挂出一道小彩虹。", "The waterfall roars and a small rainbow hangs in the spray.", None),
}


class PropsMixin:
    def props_state(self) -> dict:
        saved = self.db.get_kv("props") or {}
        return {"total": len(PROPS), "count": saved.get("count", {}), "last": saved.get("last", {})}

    def interact(self, prop_id: str) -> dict:
        """One poke. The animation count always advances; the world reacts at most once per tick per object."""
        if prop_id not in PROPS:
            raise KeyError(prop_id)
        zone, name_zh, name_en, line_zh, line_en, effect = PROPS[prop_id]
        with self._props_lock:
            saved = self.db.get_kv("props") or {}
            count, last = saved.get("count", {}), saved.get("last", {})
            tick = int(self.db.get_kv("tick", 0))
            fresh = last.get(prop_id) != tick
            count[prop_id] = count.get(prop_id, 0) + 1
            last[prop_id] = tick
            self.db.set_kv("props", {"count": count, "last": last})
            item = None
            if fresh:
                if prop_id == "mochi":
                    zone = self.db.get_kv("cat_zone", "rain_veranda")
                self.db.set_kv("micro_event", {"en": line_en, "zh": line_zh, "zone_id": zone, "tick": tick})
                item = self._prop_effect(effect, zone, tick)
        self.version += 1
        return {"id": prop_id, "name_zh": name_zh, "name_en": name_en, "line_zh": line_zh, "line_en": line_en,
                "noticed": fresh, "item": item}

    def _prop_effect(self, effect, zone: str, tick: int):
        if not effect:
            return None
        if effect[0] == "bell":
            self.ring_bell()
        elif effect[0] == "zone":
            _, zone_id, key, value = effect
            self._set_zone(zone_id, key, value)
        elif effect[0] == "item":
            _, name, desc = effect
            # small finds only: at most two lying in a zone, so they cannot crowd clues or crafted things out of the
            # prompt (it lists the four newest items)
            loose = [i for i in self.db.list_items() if not i["holder_id"]]
            here = [i for i in loose if i["zone_id"] == zone and i["origin"] == "prop"]
            if len(here) < 2 and not any(i["name"] == name for i in loose):
                self.db.add_item(name, desc, zone, origin="prop", tick=tick)
                return name
        return None
