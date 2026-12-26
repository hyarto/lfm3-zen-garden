"""Newer endpoints (kept apart from the original API, which stays unchanged)."""
import asyncio
from typing import Optional

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, StreamingResponse
from pydantic import BaseModel, Field

import goals
from garden_command import parse_command
from garden_export import export_html, export_markdown


class WhisperReq(BaseModel):
    resident_id: str
    message: str = Field("", max_length=240)
    gift: str = Field("", max_length=60)


class InteractReq(BaseModel):
    prop: str = Field(..., max_length=40)


class CommandReq(BaseModel):
    text: str = Field(..., max_length=400)


class MysteryReq(BaseModel):
    key: str = Field("", max_length=40)


class ClusterReq(BaseModel):
    enabled: bool


class WorkReq(BaseModel):
    resident_id: str
    order: str = Field(..., pattern="^(urge|holiday|bonus)$")


class ResidentReq(BaseModel):
    name: str
    persona: str
    role: str = ""
    name_zh: str = ""
    color: str = "#facc15"
    zone_id: str = "tea_pavilion"
    visitor_days: int = 0
    persona_zh: str = ""
    role_zh: str = ""
    quirk: str = ""
    quirk_zh: str = ""


class ProfileReq(BaseModel):
    """Only the fields that are sent are changed."""
    name_en: Optional[str] = None
    name_zh: Optional[str] = None
    role_en: Optional[str] = None
    role_zh: Optional[str] = None
    color: Optional[str] = None
    persona_en: Optional[str] = None
    persona_zh: Optional[str] = None
    quirk_en: Optional[str] = None
    quirk_zh: Optional[str] = None


class GoalReq(BaseModel):
    title: str
    purpose: str = ""
    action: str = ""
    zone_id: str = ""
    target: int = 3


class GoalFinishReq(BaseModel):
    status: str = "done"


async def sse_events(engine, is_disconnected, poll_s: float = 0.4):
    last, idle = None, 0.0
    while not await is_disconnected():
        if engine.version != last:
            last, idle = engine.version, 0.0
            yield f"event: change\ndata: {last}\n\n"
        elif idle >= 15:
            idle = 0.0
            yield ": keepalive\n\n"
        await asyncio.sleep(poll_s)
        idle += poll_s


def build_router(engine, db) -> APIRouter:
    router = APIRouter()

    @router.get("/api/stream")
    async def stream(request: Request):
        return StreamingResponse(sse_events(engine, request.is_disconnected), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    def whisper(resident_id: str, message: str, gift: str = ""):
        if not (message.strip() or gift.strip()):
            raise HTTPException(400, "message or gift required")
        try:
            return engine.whisper(resident_id, message.strip(), gift.strip())
        except KeyError:
            raise HTTPException(404, "Resident not found")

    @router.post("/api/gardener/whisper")
    def gardener_whisper(req: WhisperReq):
        return {"ok": True, "event": whisper(req.resident_id, req.message, req.gift)}

    @router.post("/api/gardener/command")
    def gardener_command(req: CommandReq):
        actions = parse_command(req.text, db.list_residents(), db.list_zones())
        if not actions:
            raise HTTPException(422, "No command recognised")
        for a in actions:
            if a["type"] == "weather":
                engine.set_weather(a["weather"])
            elif a["type"] == "bell":
                engine.ring_bell()
            elif a["type"] == "speed":
                engine.set_speed(a["speed"])
            elif a["type"] == "drop_item":
                db.add_item(a["name"], "", a["zone_id"], origin="gardener", tick=int(db.get_kv("tick", 0)))
                engine.version += 1
            elif a["type"] == "whisper":
                a["reply"] = whisper(a["resident_id"], a["message"][:240])["say"]
        return {"ok": True, "actions": actions}

    @router.post("/api/gardener/interact")
    def gardener_interact(req: InteractReq):
        try:
            return {"ok": True, **engine.interact(req.prop)}
        except KeyError:
            raise HTTPException(404, "Nothing there")

    @router.post("/api/gardener/mystery")
    def gardener_mystery(req: MysteryReq):
        try:
            return {"ok": True, "mystery": engine.start_mystery(req.key)}
        except ValueError as e:
            raise HTTPException(409 if engine.mystery() else 400, str(e))

    @router.post("/api/gardener/work")
    def gardener_work(req: WorkReq):
        try:
            return {"ok": True, "work": engine.gardener_work_order(req.resident_id, req.order)}
        except ValueError as e:
            raise HTTPException(404, str(e))

    @router.post("/api/control/cluster")
    def control_cluster(req: ClusterReq):
        engine.set_cluster_sync(req.enabled)
        return {"ok": True, "enabled": req.enabled}

    @router.post("/api/residents")
    def create_resident(req: ResidentReq):
        try:
            return {"ok": True, "resident": engine.create_resident(**req.model_dump())}
        except ValueError as e:
            raise HTTPException(400, str(e))

    def roster(call):
        try:
            return call()
        except KeyError:
            raise HTTPException(404, "Resident not found")
        except ValueError as e:
            raise HTTPException(400, str(e))

    @router.patch("/api/residents/{res_id}")
    def update_resident(res_id: str, req: ProfileReq):
        changes = req.model_dump(exclude_none=True)
        return {"ok": True, "resident": roster(lambda: engine.update_resident(res_id, changes))}

    @router.post("/api/residents/{res_id}/reset")
    def reset_resident(res_id: str):
        return {"ok": True, "resident": roster(lambda: engine.reset_resident(res_id))}

    @router.get("/api/goal_options")
    def goal_options():
        return {"actions": goals.options()}

    @router.post("/api/residents/{res_id}/goal")
    def set_goal(res_id: str, req: GoalReq):
        return {"ok": True, "goal": roster(lambda: engine.set_goal(res_id, **req.model_dump()))}

    @router.post("/api/residents/{res_id}/goal/finish")
    def finish_goal(res_id: str, req: GoalFinishReq):
        return {"ok": True, "goal": roster(lambda: engine.finish_goal(res_id, req.status))}

    @router.delete("/api/residents/{res_id}")
    def retire_resident(res_id: str):
        try:
            with engine._step_lock:  # not while a tick is moving them and what they carry
                engine.retire_resident(res_id)
        except KeyError:
            raise HTTPException(404, "Resident not found")
        except ValueError as e:
            raise HTTPException(400, str(e))
        return {"ok": True}

    @router.get("/api/history/range")
    def history_range():
        row = db.query("SELECT COALESCE(MIN(tick),0) AS min_tick, COALESCE(MAX(tick),0) AS max_tick FROM events")[0]
        return row

    @router.get("/api/history/tick/{tick}")
    def history_tick(tick: int):
        """World positions as of `tick`: each resident's latest event at or before it."""
        rows = db.query("SELECT * FROM events WHERE id IN (SELECT MAX(id) FROM events WHERE tick<=? "
                        "AND tick>=? GROUP BY resident_id) ORDER BY resident_id", (tick, tick - 3))
        return {"tick": tick, "events": rows}

    @router.get("/api/history/highlights")
    def history_highlights(day: Optional[int] = None, limit: int = 50):
        sql = ("SELECT * FROM events WHERE (vision_used=1 OR action_type IN "
               "('pin_note','start_ritual','whisper','pick_up','find_clue','solve_mystery',"
               "'craft_tea','craft_chime','bind_book'))")
        args: tuple = ()
        if day is not None:
            sql, args = sql + " AND sim_day=?", (day,)
        return {"events": db.query(sql + " ORDER BY id DESC LIMIT ?", args + (min(200, max(1, limit)),))}

    @router.get("/api/export/day/{day}")
    def export_day(day: int, fmt: str = "md"):
        if fmt == "html":
            return HTMLResponse(export_html(db, day))
        if fmt == "md":
            return PlainTextResponse(export_markdown(db, day), media_type="text/markdown; charset=utf-8",
                                     headers={"Content-Disposition": f'attachment; filename="zen-day-{day}.md"'})
        raise HTTPException(400, "fmt must be md or html")

    return router
