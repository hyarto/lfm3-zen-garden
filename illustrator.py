"""
Self-referential Chronicle Illustrator: Daily Chronicle -> Qwen-Image (LAN) -> PNG -> Gallery Easel
-> LFM3-VL looks at its own history the next morning.

Optional LAN service; runs in a background thread and never blocks or breaks a tick.
QWEN_IMG_URL=off disables it.
"""
import base64
import io
import json
import os
import threading
import urllib.request

DEFAULT_URL = "http://192.168.124.16:18080/v1/images/generations"
DEFAULT_SIZE = os.environ.get("ZEN_ILLUSTRATOR_SIZE", "512x512")
TIMEOUT = int(os.environ.get("ZEN_ILLUSTRATOR_TIMEOUT", "240"))
MAX_BYTES = 20 * 1024 * 1024


def image_prompt(chronicle: dict) -> str:
    scene = " ".join(filter(None, [chronicle.get("headline"), chronicle.get("summary")]))
    return ("Ink-wash ukiyo-e woodblock illustration of a tiny Japanese zen garden with its small residents, "
            "soft washi paper texture, muted indigo, moss green and persimmon, calm composition, "
            "a calico cat somewhere in the scene, no text, no lettering. "
            f"The day's story: {scene[:600]} "
            f"Mood of the poem: {(chronicle.get('poem') or '')[:200]}").strip()


def fetch_png(url: str, prompt: str, timeout: float = TIMEOUT) -> bytes:
    body = json.dumps({"prompt": prompt, "size": DEFAULT_SIZE, "response_format": "b64_json"}).encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        out = json.loads(r.read(MAX_BYTES * 2).decode())
    raw = base64.b64decode(out["data"][0]["b64_json"])
    if not raw or len(raw) > MAX_BYTES:
        raise ValueError("empty or oversized image")
    from PIL import Image
    buf = io.BytesIO()
    Image.open(io.BytesIO(raw)).convert("RGB").save(buf, "PNG")  # rejects anything that is not an image
    return buf.getvalue()


class Illustrator:
    def __init__(self, db, drops_dir: str, url: str = "", on_done=None):
        self.db = db
        self.drops_dir = drops_dir
        self.url = url or DEFAULT_URL
        self.on_done = on_done
        self._busy: dict[int, threading.Thread] = {}
        self._lock = threading.Lock()

    @classmethod
    def from_env(cls, db, drops_dir: str, on_done=None):
        url = os.environ.get("QWEN_IMG_URL", DEFAULT_URL).strip()
        return None if url.lower() in ("", "off", "0", "none") else cls(db, drops_dir, url, on_done)

    def request(self, day: int) -> bool:
        """Illustrate day `day` in the background. One job per day at a time."""
        with self._lock:
            job = self._busy.get(day)
            if job and job.is_alive():
                return False
            job = threading.Thread(target=self._run, args=(day,), daemon=True)
            self._busy[day] = job
            job.start()
        return True

    def wait(self, timeout: float = 5):
        for job in list(self._busy.values()):
            job.join(timeout)

    def _run(self, day: int):
        try:
            rows = self.db.query("SELECT * FROM chronicles WHERE sim_day=?", (day,))
            if not rows:
                return
            png = fetch_png(self.url, image_prompt(rows[0]))
            os.makedirs(self.drops_dir, exist_ok=True)
            path = os.path.join(self.drops_dir, f"chronicle_day{day}.png")
            with open(path + ".tmp", "wb") as f:
                f.write(png)
            os.replace(path + ".tmp", path)
            self.db.execute("UPDATE chronicles SET image_path=? WHERE sim_day=?", (path, day))
            pending = self.db.get_kv("easel_queue", [])
            self.db.set_kv("easel_queue", sorted(set(pending) | {day}))
            if self.on_done:
                self.on_done()
        except Exception as e:  # .16 busy or offline: the garden carries on
            print(f"[zen-garden] chronicle illustration skipped (day {day}): {e}", flush=True)
