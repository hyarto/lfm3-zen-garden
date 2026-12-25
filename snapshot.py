"""Render a small picture of one zone so the vision model can 'look around'."""
import random

from PIL import Image, ImageDraw


def render_zone(path: str, zone: dict, people: list[dict], weather: str, phase: str, cat_here: bool, seed: int = 0):
    rng = random.Random(seed)
    night = phase == "night" or weather == "starry"
    im = Image.new("RGB", (384, 384), (28, 36, 52) if night else (196, 214, 205))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 150, 384, 384], fill=(90, 92, 88) if night else (216, 208, 188))
    zid, st = zone["id"], zone.get("state", {})
    if zid == "koi_pond":
        d.ellipse([40, 180, 344, 350], fill=(36, 84, 88))
        for _ in range(int(st.get("koi_count", 7))):
            x, y = rng.randint(90, 290), rng.randint(215, 315)
            d.ellipse([x, y, x + 26, y + 10], fill=(240, 120, 40))
    elif zid == "sand_court":
        for i in range(10):
            d.arc([-40 + i * 12, 165 + i * 14, 424 - i * 12, 420], 180, 360, fill=(160, 150, 130), width=3)
        if st.get("sand") == "footprinted":
            for i in range(6):
                d.ellipse([80 + i * 40, 250 + (i % 2) * 22, 96 + i * 40, 274 + (i % 2) * 22], fill=(140, 128, 108))
    elif zid == "bamboo_path":
        for x in range(20, 384, 46):
            d.rectangle([x, 20, x + 12, 320], fill=(84, 132, 72))
    else:  # buildings
        d.polygon([(40, 110), (192, 40), (344, 110)], fill=(92, 58, 40))
        for x in (64, 312):
            d.rectangle([x, 110, x + 12, 260], fill=(120, 82, 52))
    for i, p in enumerate(people[:8]):
        x = 50 + i * 42
        d.ellipse([x, 262, x + 24, 286], fill=(235, 205, 170))
        d.rectangle([x - 4, 286, x + 28, 336], fill=p["color"])
    if cat_here:
        d.ellipse([300, 330, 350, 366], fill=(226, 150, 80))
        d.polygon([(304, 336), (308, 316), (320, 332)], fill=(226, 150, 80))
    if weather in ("rain", "sunshower"):
        for _ in range(140):
            x, y = rng.randint(0, 383), rng.randint(0, 370)
            d.line([x, y, x - 4, y + 12], fill=(120, 150, 200))
    elif weather == "mist":
        im = Image.blend(im, Image.new("RGB", im.size, (215, 218, 216)), 0.4)
    im.save(path, "PNG")
