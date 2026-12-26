"""
Homelab Cluster Barometer: optional, off by default. Polls CLUSTER_URL about once a minute and
turns telemetry into weather. Network work happens in a background thread and failures are
only reported, never raised into the simulation.

The telemetry schema is not fixed: numbers are picked up by common key names (see _KEYS), and
status["error"] says so when nothing is recognised.
"""
import json
import os
import re
import threading
import time
import urllib.request

import feed

DEFAULT_URL = "http://192.168.124.16:18099/api/cluster"
INTERVAL = 60
HOT_TEMP, HEAVY_LOAD, QUIET_LOAD = 78.0, 0.75, 0.15
MILESTONE = 500

_KEYS = {
    "temp": re.compile(r"^(?:(?:cpu|gpu|soc)_?)?temp(?:erature)?(?:_?c)?$", re.I),
    "load": re.compile(r"^(?:(?:cpu|gpu)_?)?(?:util(?:ization)?|usage|percent|pct|load)(?:_?(?:percent|pct))?$", re.I),
    "images": re.compile(r"^(?:total_images|images_total|image_count|feed_count|feed_total|latest_seq)$", re.I),
}
EVENTS = {
    "humid": ("The air turns warm and heavy, like a kettle somewhere far off.", "空气忽然又暖又潮，像远处有壶水在烧。"),
    "thunder": ("Distant thunder rolls beyond the garden wall.", "院墙外滚过一阵闷雷。"),
    "quiet": ("The night goes crisp and clear; fireflies come out in crowds.", "夜色清透，流萤成群飞出来了。"),
}
WEATHER = {"humid": "mist", "thunder": "rain", "quiet": "starry"}


def read_metrics(data) -> dict:
    """{temp: hottest, load: mean 0..1, images: highest} - missing ones are None."""
    # First-class support for Box .16 Cluster Dashboard (/api/cluster)
    if isinstance(data, dict) and isinstance(data.get("cluster"), dict) and "online_nodes" in data["cluster"]:
        cl = data["cluster"]
        # Use cluster-wide average NPU temp (falls back to hottest_temp_c) so 1 bursty box doesn't lock humid forever
        temp = cl.get("win_avg_temp_npu")
        if temp is None:
            temp = cl.get("hottest_temp_c")
        loads = [float(cl[k]) / 100.0 for k in ("cur_avg_cpu", "cur_avg_npu") if isinstance(cl.get(k), (int, float))]
        load = round(max(loads), 3) if loads else None
        imgs = None
        g22 = cl.get("gpu22") or {}
        fc = g22.get("feed_consumer") or {}
        if isinstance(fc.get("session_generated"), (int, float)) and fc["session_generated"] > 0:
            imgs = int(fc["session_generated"])
        return {
            "temp": round(float(temp), 1) if isinstance(temp, (int, float)) else None,
            "load": load,
            "images": imgs,
        }

    found: dict[str, list[float]] = {k: [] for k in _KEYS}

    def walk(node, key=""):
        if isinstance(node, dict):
            for k, v in node.items():
                walk(v, str(k))
        elif isinstance(node, list):
            for v in node:
                walk(v, key)
        elif isinstance(node, (int, float)) and not isinstance(node, bool):
            for name, pattern in _KEYS.items():
                if pattern.match(key):
                    found[name].append(float(node))

    walk(data)
    temps = [t for t in found["temp"] if 0 < t < 130]
    loads = [v / 100 if v > 1 else v for v in found["load"] if 0 <= v <= 100]
    return {"temp": max(temps) if temps else None,
            "load": round(sum(loads) / len(loads), 3) if loads else None,
            "images": int(max(found["images"])) if found["images"] else None}


def mood_of(metrics: dict, phase: str) -> str:
    temp, load = metrics.get("temp"), metrics.get("load")
    if temp is not None and temp >= HOT_TEMP:
        return "humid"
    if load is not None and load >= HEAVY_LOAD:
        return "thunder"
    if load is not None and load <= QUIET_LOAD and phase == "night":
        return "quiet"
    return "calm"


class Barometer:
    def __init__(self, db, drops_dir: str, url: str = "", feed_url: str = "", on_delivery=None):
        self.db, self.drops_dir = db, drops_dir
        self.url = url or os.environ.get("CLUSTER_URL", DEFAULT_URL)
        self.feed_url = feed_url.rstrip("/")
        self.on_delivery = on_delivery
        self.metrics: dict = {}
        self.error = ""
        self.updated = 0.0
        self._last_try = 0.0
        self._thread = None

    def enabled(self) -> bool:
        return bool(self.db.get_kv("cluster_sync", False))

    def maybe_poll(self, force: bool = False):
        if not self.enabled() or (self._thread and self._thread.is_alive()):
            return
        if not force and time.time() - self._last_try < INTERVAL:
            return
        self._last_try = time.time()
        self._thread = threading.Thread(target=self.poll, daemon=True)
        self._thread.start()

    def wait(self, timeout: float = 5):
        if self._thread:
            self._thread.join(timeout)

    def poll(self):
        try:
            with urllib.request.urlopen(self.url, timeout=6) as r:
                metrics = read_metrics(json.loads(r.read(2 * 1024 * 1024).decode()))
        except Exception as e:
            self.metrics, self.error = {}, f"cluster unreachable: {e}"[:160]
            return
        if metrics["images"] is None and self.feed_url:  # the feed's own sequence number counts pictures
            try:
                metrics["images"] = max((int(i["seq"]) for i in feed.manifest(self.feed_url)), default=None)
            except Exception:
                pass
        self.metrics, self.updated = metrics, time.time()
        self.error = "" if any(v is not None for v in metrics.values()) else "no recognised metrics in cluster JSON"
        if metrics["images"] is not None:
            self._milestone(metrics["images"])

    def _milestone(self, images: int):
        mark = self.db.get_kv("cluster_mark")
        step = images // MILESTONE
        if mark is None or step <= mark:
            if mark is None or step < mark:  # first look, or the counter was reset
                self.db.set_kv("cluster_mark", step)
            return
        try:
            seq, path = feed.fetch_postcard(self.feed_url, self.drops_dir, newest=True)
        except Exception as e:  # leave the mark: try again next poll
            self.error = f"postcard not delivered: {e}"[:160]
            return
        self.db.set_kv("cluster_mark", step)
        tick = int(self.db.get_kv("tick", 0))
        self.db.add_item(f"Postcard #{seq}", f"The postman brought this to mark {step * MILESTONE} pictures.",
                         "gallery_easel", origin="feed16_photo", image_path=path, tick=tick)
        from garden_engine import sim_clock
        self.db.add_notice("Gallery Club", "The postman left a new postcard on the easel.",
                           sim_day=sim_clock(tick)[0], tick=tick)
        if self.on_delivery:
            self.on_delivery()

    def status(self) -> dict:
        return {"enabled": self.enabled(), "mood": self.db.get_kv("cluster_mood", "calm") if self.enabled() else "calm",
                "metrics": self.metrics, "error": self.error, "updated": self.updated}
