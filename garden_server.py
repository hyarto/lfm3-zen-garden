"""
Zen Garden FastAPI Server (port 18300 on M4 MacBook Air).
Exposes live garden state, timeline events, resident inspector, Gardener interventions
(drop item, drop/upload image for LFM3-VL Vision, pull random Feed photo from .16,
change weather, ring bell, pin note, toggle language/speed, manual step, chronicle + TTS preview).
"""
import base64
import io
import json
import os
import time
import urllib.request
import uuid
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image
from pydantic import BaseModel

from cluster import Barometer
from feed import fetch_postcard
from garden_api import build_router
from garden_db import GardenDB
from garden_engine import GardenEngine, SPEED_INTERVALS, WEATHERS
from illustrator import Illustrator
from residents import one_line
from runner_backends import create_runner

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.environ.get("ZEN_MODEL_PATH", os.path.join(BASE_DIR, "models", "LFM3-VL-2B-MLX-6bit"))
DB_PATH = os.environ.get("ZEN_DB_PATH", os.path.join(BASE_DIR, "data", "garden.sqlite3"))
DROPS_DIR = os.path.join(BASE_DIR, "data", "drops")
STATIC_DIR = os.path.join(BASE_DIR, "static")
FEED16_URL = os.environ.get("FEED16_URL", "http://192.168.124.16:18090").rstrip("/")
TTS15_URL = os.environ.get("TTS15_URL", "http://192.168.124.15:18090").rstrip("/")

os.makedirs(DROPS_DIR, exist_ok=True)
os.makedirs(STATIC_DIR, exist_ok=True)

db = GardenDB(DB_PATH)
runner = create_runner(MODEL_PATH)
engine = GardenEngine(db, runner, tts_url=TTS15_URL)


def _illustrated():
    engine.version += 1


engine.illustrator = Illustrator.from_env(db, DROPS_DIR, on_done=_illustrated)
engine.barometer = Barometer(db, DROPS_DIR, feed_url=FEED16_URL, on_delivery=_illustrated)

app = FastAPI(title="LFM3-VL-2B Zen Garden")
app.include_router(build_router(engine, db))


@app.on_event("startup")
def _on_startup():
    engine.start_background()


@app.on_event("shutdown")
def _on_shutdown():
    engine.stop_background()


@app.get("/", response_class=HTMLResponse)
def index():
    p = os.path.join(STATIC_DIR, "index.html")
    if not os.path.isfile(p):
        return HTMLResponse("<h1>Zen Garden UI missing</h1>", status_code=404)
    with open(p, "r", encoding="utf-8") as f:
        return HTMLResponse(f.read())


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/health")
def health():
    return {
        "ok": True,
        "model_loaded": runner.loaded,
        "model": runner.model_name,
        "tick": db.get_kv("tick", 0),
        "speed": db.get_kv("speed", "zen"),
        "runner_stats": runner.stats,
    }


@app.get("/api/state")
def get_state():
    return engine.get_snapshot()


@app.get("/api/events")
def get_events(limit: int = 80, resident_id: Optional[str] = None, after_id: int = 0):
    return {"events": db.list_events(limit=min(300, max(1, limit)), resident_id=resident_id, after_id=after_id)}


@app.get("/api/residents/{res_id}")
def get_resident_detail(res_id: str):
    res_list = [r for r in db.list_residents() if r["id"] == res_id]
    if not res_list:
        raise HTTPException(404, "Resident not found")
    return {
        "resident": res_list[0],
        "memories": db.list_memories(res_id, limit=20),
        "relationships": db.list_relationships(res_id),
        "events": db.list_events(limit=30, resident_id=res_id),
        "goals": engine.goal_history(res_id),
    }


@app.get("/drops/{filename}")
def get_drop_image(filename: str):
    safe = os.path.basename(filename)
    p = os.path.join(DROPS_DIR, safe)
    if not os.path.isfile(p):
        raise HTTPException(404, "Image not found")
    return FileResponse(p)


def check_zone(zone_id: str):
    if zone_id not in {z["id"] for z in db.list_zones()}:
        raise HTTPException(400, "Unknown zone")


class SpeedReq(BaseModel):
    speed: str


@app.post("/api/control/speed")
def set_speed(req: SpeedReq):
    if req.speed not in SPEED_INTERVALS:
        raise HTTPException(400, f"Invalid speed, expected one of {list(SPEED_INTERVALS.keys())}")
    engine.set_speed(req.speed)
    return {"ok": True, "speed": req.speed}


class LangReq(BaseModel):
    lang: str


@app.post("/api/control/lang")
def set_lang(req: LangReq):
    if req.lang not in ("en", "zh"):
        raise HTTPException(400, "lang must be 'en' or 'zh'")
    engine.set_lang(req.lang)
    return {"ok": True, "lang": req.lang}


class WeatherReq(BaseModel):
    weather: str


@app.post("/api/control/weather")
def set_weather(req: WeatherReq):
    if req.weather not in WEATHERS:
        raise HTTPException(400, f"Invalid weather, expected one of {WEATHERS}")
    engine.set_weather(req.weather)
    return {"ok": True, "weather": req.weather}


@app.post("/api/control/step")
def manual_step():
    try:
        return engine.step_once()
    except OSError as e:  # model server down or timing out; the tick will be retried
        raise HTTPException(502, f"Model backend error: {e}")


class BellReq(BaseModel):
    message: str = ""


@app.post("/api/gardener/bell")
def gardener_bell(req: BellReq):
    engine.ring_bell(req.message)
    return {"ok": True}


class NoteReq(BaseModel):
    content: str
    author: str = "Gardener"


@app.post("/api/gardener/note")
def gardener_note(req: NoteReq):
    txt = one_line(req.content)  # prompts are line-based
    if not txt:
        raise HTTPException(400, "Note content required")
    tick = int(db.get_kv("tick", 0))
    from garden_engine import sim_clock
    day, _, _, _, _ = sim_clock(tick)
    db.add_notice(req.author.strip() or "Gardener", txt, sim_day=day, tick=tick)
    return {"ok": True}


class DropItemReq(BaseModel):
    name: str
    description: str = ""
    zone_id: str = "tea_pavilion"


@app.post("/api/gardener/drop_item")
def gardener_drop_item(req: DropItemReq):
    name = one_line(req.name)[:60]
    if not name:
        raise HTTPException(400, "Item name required")
    check_zone(req.zone_id)
    tick = int(db.get_kv("tick", 0))
    item_id = db.add_item(name, one_line(req.description)[:200], req.zone_id, origin="gardener", tick=tick)
    return {"ok": True, "item_id": item_id}


@app.post("/api/gardener/drop_photo")
async def gardener_drop_photo(
    zone_id: str = Form("tea_pavilion"),
    name: str = Form("Mysterious Photograph"),
    description: str = Form("A photo left on the stone table by the Gardener."),
    file: UploadFile = File(...),
):
    check_zone(zone_id)
    raw = await file.read()
    if not raw or len(raw) > 15 * 1024 * 1024:
        raise HTTPException(400, "Empty or oversized image")
    try:
        Image.open(io.BytesIO(raw)).verify()
    except Exception:
        raise HTTPException(400, "Not a readable image")
    ext = os.path.splitext(file.filename or "photo.png")[1].lower()
    if ext not in (".png", ".jpg", ".jpeg", ".webp"):
        ext = ".png"
    fname = f"drop_{int(time.time())}_{uuid.uuid4().hex[:6]}{ext}"
    full_path = os.path.join(DROPS_DIR, fname)
    with open(full_path, "wb") as f:
        f.write(raw)
    tick = int(db.get_kv("tick", 0))
    item_id = db.add_item(
        one_line(name)[:60] or "Mysterious Photograph",
        one_line(description)[:200] or "A photo left by the Gardener.",
        zone_id,
        origin="gardener_photo",
        image_path=full_path,
        tick=tick,
    )
    return {"ok": True, "item_id": item_id, "image_url": f"/drops/{fname}"}


class DropFeedPhotoReq(BaseModel):
    zone_id: str = "tea_pavilion"


@app.post("/api/gardener/drop_from_feed")
def gardener_drop_from_feed(req: DropFeedPhotoReq):
    """Cross-cluster magic: fetch the latest keeper image from Box .16 24h Feed and drop it into the garden for LFM3-VL-2B residents to see!"""
    check_zone(req.zone_id)
    try:
        seq, full_path = fetch_postcard(FEED16_URL, DROPS_DIR)
        tick = int(db.get_kv("tick", 0))
        item_id = db.add_item(
            f"Postcard #{seq}",
            "A glossy postcard from the 24h Feed Studio left on the table.",
            req.zone_id,
            origin="feed16_photo",
            image_path=full_path,
            tick=tick,
        )
        return {"ok": True, "item_id": item_id, "seq": seq, "image_url": f"/drops/{os.path.basename(full_path)}"}
    except LookupError as e:
        raise HTTPException(502, str(e))
    except Exception as e:
        raise HTTPException(502, f"Failed to pull image from .16 Feed: {e}")


@app.post("/api/chronicle/now")
def chronicle_now():
    try:
        ch = engine.generate_chronicle_now()
    except OSError as e:
        raise HTTPException(502, f"Model backend error: {e}")
    return {"ok": True, "chronicle": ch}


class SpeakReq(BaseModel):
    text: str
    emotion: str = "auto"


@app.post("/api/tts/speak_wav")
def tts_speak_wav(req: SpeakReq):
    """Synthesize spoken garden narration via Box .15 March-7th TTS and return WAV bytes to browser."""
    txt = req.text.strip()[:500]
    if not txt:
        raise HTTPException(400, "Empty text")
    payload = json.dumps({
        "input": txt,
        "voice": "march7",
        "emotion": req.emotion or "auto",
        "response_format": "wav",
        "stream": False,
    }).encode("utf-8")
    try:
        r = urllib.request.Request(
            f"{TTS15_URL}/v1/audio/speech",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(r, timeout=45) as resp:
            wav = resp.read()
        from fastapi.responses import Response
        return Response(content=wav, media_type="audio/wav")
    except Exception as e:
        raise HTTPException(502, f"Box .15 TTS error: {e}")

