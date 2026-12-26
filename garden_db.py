"""
SQLite WAL persistence for Zen Garden (~/zen-garden/data/garden.sqlite3).
Stores world state, zones, residents, items (including Gardener image drops),
events timeline, memories, relationships, noticeboard, and daily chronicles.
"""
import json
import os
import sqlite3
import threading
import time
from typing import Any, Optional


class GardenDB:
    def __init__(self, db_path: str):
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        self.db_path = db_path
        self._lock = threading.RLock()
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA synchronous=NORMAL")
        self.conn.execute("PRAGMA busy_timeout=5000")
        self._init_schema()

    def _init_schema(self):
        with self._lock:
            self.conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS world_kv (
                    k TEXT PRIMARY KEY,
                    v TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS zones (
                    id TEXT PRIMARY KEY,
                    name_en TEXT NOT NULL,
                    name_zh TEXT NOT NULL,
                    x REAL NOT NULL,
                    y REAL NOT NULL,
                    desc_en TEXT NOT NULL,
                    desc_zh TEXT NOT NULL,
                    state_json TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS residents (
                    id TEXT PRIMARY KEY,
                    name_en TEXT NOT NULL,
                    name_zh TEXT NOT NULL,
                    role_en TEXT NOT NULL,
                    role_zh TEXT NOT NULL,
                    color TEXT NOT NULL,
                    persona_en TEXT NOT NULL,
                    persona_zh TEXT NOT NULL,
                    quirk_en TEXT NOT NULL,
                    quirk_zh TEXT NOT NULL,
                    zone_id TEXT NOT NULL,
                    mood TEXT NOT NULL DEFAULT 'calm',
                    energy REAL NOT NULL DEFAULT 0.8,
                    last_thought TEXT NOT NULL DEFAULT '',
                    last_action TEXT NOT NULL DEFAULT '',
                    last_say TEXT NOT NULL DEFAULT '',
                    last_tick INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    zone_id TEXT NOT NULL,
                    holder_id TEXT NOT NULL DEFAULT '',
                    image_path TEXT NOT NULL DEFAULT '',
                    origin TEXT NOT NULL DEFAULT 'garden',
                    inspected_by_json TEXT NOT NULL DEFAULT '[]',
                    created_tick INTEGER NOT NULL DEFAULT 0,
                    created_at REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tick INTEGER NOT NULL,
                    sim_day INTEGER NOT NULL,
                    sim_time TEXT NOT NULL,
                    weather TEXT NOT NULL,
                    zone_id TEXT NOT NULL,
                    resident_id TEXT NOT NULL,
                    resident_name TEXT NOT NULL,
                    thought TEXT NOT NULL DEFAULT '',
                    moved_from TEXT NOT NULL DEFAULT '',
                    moved_to TEXT NOT NULL DEFAULT '',
                    action_type TEXT NOT NULL DEFAULT '',
                    action_detail TEXT NOT NULL DEFAULT '',
                    say TEXT NOT NULL DEFAULT '',
                    vision_used INTEGER NOT NULL DEFAULT 0,
                    created_at REAL NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_events_tick ON events(tick DESC);
                CREATE INDEX IF NOT EXISTS idx_events_resident ON events(resident_id, id DESC);
                CREATE INDEX IF NOT EXISTS idx_events_zone ON events(zone_id, id DESC);

                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    resident_id TEXT NOT NULL,
                    sim_day INTEGER NOT NULL,
                    kind TEXT NOT NULL DEFAULT 'reflection',
                    content TEXT NOT NULL,
                    created_at REAL NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_memories_res ON memories(resident_id, id DESC);

                CREATE TABLE IF NOT EXISTS relationships (
                    res_a TEXT NOT NULL,
                    res_b TEXT NOT NULL,
                    affinity REAL NOT NULL DEFAULT 0.0,
                    note TEXT NOT NULL DEFAULT '',
                    updated_at REAL NOT NULL,
                    PRIMARY KEY (res_a, res_b)
                );

                CREATE TABLE IF NOT EXISTS noticeboard (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    author TEXT NOT NULL,
                    content TEXT NOT NULL,
                    sim_day INTEGER NOT NULL,
                    tick INTEGER NOT NULL,
                    created_at REAL NOT NULL
                );

                CREATE TABLE IF NOT EXISTS chronicles (
                    sim_day INTEGER PRIMARY KEY,
                    headline TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    poem TEXT NOT NULL DEFAULT '',
                    created_at REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS projects (
                    resident_id TEXT PRIMARY KEY,
                    title_en TEXT NOT NULL,
                    title_zh TEXT NOT NULL,
                    action_type TEXT NOT NULL,
                    progress INTEGER NOT NULL DEFAULT 0,
                    start_day INTEGER NOT NULL DEFAULT 1
                );
                CREATE TABLE IF NOT EXISTS goals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    resident_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    purpose TEXT NOT NULL DEFAULT '',
                    action TEXT NOT NULL DEFAULT '',
                    zone_id TEXT NOT NULL DEFAULT '',
                    target INTEGER NOT NULL DEFAULT 0,
                    progress INTEGER NOT NULL DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'active',
                    start_day INTEGER NOT NULL DEFAULT 1,
                    end_day INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS item_votes (
                    item_id INTEGER NOT NULL,
                    resident_id TEXT NOT NULL,
                    vote TEXT NOT NULL,
                    comment TEXT NOT NULL DEFAULT '',
                    PRIMARY KEY (item_id, resident_id)
                );
                CREATE TABLE IF NOT EXISTS legends (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sim_day INTEGER NOT NULL,
                    mystery TEXT NOT NULL,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS work_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sim_day INTEGER NOT NULL,
                    resident_id TEXT NOT NULL,
                    verdict TEXT NOT NULL,
                    pay INTEGER NOT NULL,
                    rep INTEGER NOT NULL,
                    work INTEGER NOT NULL DEFAULT 0,
                    slack INTEGER NOT NULL DEFAULT 0,
                    lazy INTEGER NOT NULL DEFAULT 0,
                    absent INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS rituals (
                    name TEXT PRIMARY KEY,
                    zone_id TEXT NOT NULL,
                    hour INTEGER NOT NULL,
                    founder TEXT NOT NULL,
                    created_tick INTEGER NOT NULL DEFAULT 0
                );
                """
            )
            self._add_column("memories", "salience", "REAL NOT NULL DEFAULT 0.5")
            self._add_column("residents", "active", "INTEGER NOT NULL DEFAULT 1")
            self._add_column("residents", "is_custom", "INTEGER NOT NULL DEFAULT 0")
            self._add_column("residents", "leaves_day", "INTEGER NOT NULL DEFAULT 0")
            self._add_column("residents", "persona_edited", "INTEGER NOT NULL DEFAULT 0")
            self._add_column("chronicles", "image_path", "TEXT NOT NULL DEFAULT ''")
            self.conn.commit()

    def _add_column(self, table: str, column: str, decl: str):
        """Idempotent migration for databases created by older versions."""
        cols = {r[1] for r in self.conn.execute(f"PRAGMA table_info({table})")}
        if column not in cols:
            self.conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {decl}")

    def get_kv(self, k: str, default: Any = None) -> Any:
        with self._lock:
            row = self.conn.execute("SELECT v FROM world_kv WHERE k=?", (k,)).fetchone()
            if not row:
                return default
            try:
                return json.loads(row["v"])
            except Exception:
                return row["v"]

    def set_kv(self, k: str, v: Any):
        with self._lock:
            self.conn.execute(
                "INSERT OR REPLACE INTO world_kv(k, v) VALUES(?, ?)",
                (k, json.dumps(v, ensure_ascii=False)),
            )
            self.conn.commit()

    def count_residents(self) -> int:
        with self._lock:
            return int(self.conn.execute("SELECT COUNT(*) FROM residents").fetchone()[0])

    def upsert_zone(self, z: dict):
        with self._lock:
            self.conn.execute(
                """INSERT OR REPLACE INTO zones(id, name_en, name_zh, x, y, desc_en, desc_zh, state_json)
                   VALUES(?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    z["id"], z["name_en"], z["name_zh"], float(z["x"]), float(z["y"]),
                    z["desc_en"], z["desc_zh"], json.dumps(z["state"], ensure_ascii=False),
                ),
            )
            self.conn.commit()

    def update_zone_state(self, zone_id: str, state: dict):
        with self._lock:
            self.conn.execute(
                "UPDATE zones SET state_json=? WHERE id=?",
                (json.dumps(state, ensure_ascii=False), zone_id),
            )
            self.conn.commit()

    def list_zones(self) -> list[dict]:
        with self._lock:
            rows = self.conn.execute("SELECT * FROM zones ORDER BY id").fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["state"] = json.loads(d.pop("state_json"))
                out.append(d)
            return out

    def upsert_resident(self, r: dict):
        with self._lock:
            self.conn.execute(
                """INSERT OR REPLACE INTO residents(
                    id, name_en, name_zh, role_en, role_zh, color,
                    persona_en, persona_zh, quirk_en, quirk_zh,
                    zone_id, mood, energy, last_thought, last_action, last_say, last_tick
                ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    r["id"], r["name_en"], r["name_zh"], r["role_en"], r["role_zh"], r["color"],
                    r["persona_en"], r["persona_zh"], r["quirk_en"], r["quirk_zh"],
                    r["zone_id"], r.get("mood", "calm"), float(r.get("energy", 0.8)),
                    r.get("last_thought", ""), r.get("last_action", ""), r.get("last_say", ""),
                    int(r.get("last_tick", 0)),
                ),
            )
            self.conn.commit()

    def update_resident_runtime(
        self, res_id: str, zone_id: str, mood: str, energy: float,
        thought: str, action: str, say: str, tick: int
    ):
        with self._lock:
            self.conn.execute(
                """UPDATE residents
                   SET zone_id=?, mood=?, energy=?, last_thought=?, last_action=?, last_say=?, last_tick=?
                   WHERE id=?""",
                (zone_id, mood, float(energy), thought, action, say, int(tick), res_id),
            )
            self.conn.commit()

    def list_residents(self, include_retired: bool = False) -> list[dict]:
        with self._lock:
            rows = self.conn.execute("SELECT * FROM residents" + ("" if include_retired else " WHERE active=1") + " ORDER BY id").fetchall()
            return [dict(r) for r in rows]

    def add_item(
        self, name: str, description: str, zone_id: str,
        origin: str = "gardener", image_path: str = "", tick: int = 0
    ) -> int:
        with self._lock:
            cur = self.conn.execute(
                """INSERT INTO items(name, description, zone_id, holder_id, image_path, origin, inspected_by_json, created_tick, created_at)
                   VALUES(?, ?, ?, '', ?, ?, '[]', ?, ?)""",
                (name, description, zone_id, image_path, origin, int(tick), time.time()),
            )
            self.conn.commit()
            return int(cur.lastrowid)

    def list_items(self) -> list[dict]:
        with self._lock:
            rows = self.conn.execute("SELECT * FROM items ORDER BY id DESC").fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["inspected_by"] = json.loads(d.pop("inspected_by_json") or "[]")
                out.append(d)
            return out

    def mark_item_inspected(self, item_id: int, res_id: str):
        with self._lock:
            row = self.conn.execute("SELECT inspected_by_json FROM items WHERE id=?", (item_id,)).fetchone()
            if not row:
                return
            arr = json.loads(row["inspected_by_json"] or "[]")
            if res_id not in arr:
                arr.append(res_id)
                self.conn.execute(
                    "UPDATE items SET inspected_by_json=? WHERE id=?",
                    (json.dumps(arr), item_id),
                )
                self.conn.commit()

    def move_item(self, item_id: int, zone_id: str, holder_id: str = ""):
        with self._lock:
            self.conn.execute(
                "UPDATE items SET zone_id=?, holder_id=? WHERE id=?",
                (zone_id, holder_id, item_id),
            )
            self.conn.commit()

    def delete_item(self, item_id: int):
        with self._lock:
            self.conn.execute("DELETE FROM items WHERE id=?", (item_id,))
            self.conn.commit()

    def add_event(self, ev: dict) -> int:
        with self._lock:
            cur = self.conn.execute(
                """INSERT INTO events(
                    tick, sim_day, sim_time, weather, zone_id, resident_id, resident_name,
                    thought, moved_from, moved_to, action_type, action_detail, say, vision_used, created_at
                ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    int(ev["tick"]), int(ev["sim_day"]), ev["sim_time"], ev["weather"],
                    ev["zone_id"], ev["resident_id"], ev["resident_name"],
                    ev.get("thought", ""), ev.get("moved_from", ""), ev.get("moved_to", ""),
                    ev.get("action_type", ""), ev.get("action_detail", ""), ev.get("say", ""),
                    1 if ev.get("vision_used") else 0, time.time(),
                ),
            )
            self.conn.commit()
            return int(cur.lastrowid)

    def list_events(self, limit: int = 80, resident_id: Optional[str] = None, after_id: int = 0) -> list[dict]:
        with self._lock:
            if resident_id:
                rows = self.conn.execute(
                    "SELECT * FROM events WHERE resident_id=? AND id>? ORDER BY id DESC LIMIT ?",
                    (resident_id, int(after_id), int(limit)),
                ).fetchall()
            else:
                rows = self.conn.execute(
                    "SELECT * FROM events WHERE id>? ORDER BY id DESC LIMIT ?",
                    (int(after_id), int(limit)),
                ).fetchall()
            return [dict(r) for r in rows]

    def list_events_for_day(self, sim_day: int, resident_id: Optional[str] = None) -> list[dict]:
        with self._lock:
            if resident_id:
                rows = self.conn.execute(
                    "SELECT * FROM events WHERE sim_day=? AND resident_id=? ORDER BY id ASC",
                    (int(sim_day), resident_id),
                ).fetchall()
            else:
                rows = self.conn.execute(
                    "SELECT * FROM events WHERE sim_day=? ORDER BY id ASC",
                    (int(sim_day),),
                ).fetchall()
            return [dict(r) for r in rows]

    def add_memory(self, resident_id: str, sim_day: int, content: str, kind: str = "reflection", salience: float = 0.5):
        with self._lock:
            self.conn.execute(
                "INSERT INTO memories(resident_id, sim_day, kind, content, created_at, salience) VALUES(?, ?, ?, ?, ?, ?)",
                (resident_id, int(sim_day), kind, content, time.time(), float(salience)),
            )
            self.conn.commit()

    def list_memories(self, resident_id: Optional[str] = None, limit: int = 20) -> list[dict]:
        with self._lock:
            if resident_id:
                rows = self.conn.execute(
                    "SELECT * FROM memories WHERE resident_id=? ORDER BY id DESC LIMIT ?",
                    (resident_id, int(limit)),
                ).fetchall()
            else:
                rows = self.conn.execute(
                    "SELECT * FROM memories ORDER BY id DESC LIMIT ?",
                    (int(limit),),
                ).fetchall()
            return [dict(r) for r in rows]

    def bump_relationship(self, res_a: str, res_b: str, delta: float, note: str = ""):
        if res_a == res_b:
            return
        with self._lock:
            row = self.conn.execute(
                "SELECT affinity, note FROM relationships WHERE res_a=? AND res_b=?",
                (res_a, res_b),
            ).fetchone()
            cur_aff = float(row["affinity"]) if row else 0.0
            new_aff = max(-10.0, min(10.0, cur_aff + delta))
            new_note = note or (row["note"] if row else "")
            self.conn.execute(
                "INSERT OR REPLACE INTO relationships(res_a, res_b, affinity, note, updated_at) VALUES(?, ?, ?, ?, ?)",
                (res_a, res_b, round(new_aff, 2), new_note[:160], time.time()),
            )
            self.conn.commit()

    def list_relationships(self, res_a: Optional[str] = None) -> list[dict]:
        with self._lock:
            if res_a:
                rows = self.conn.execute(
                    "SELECT * FROM relationships WHERE res_a=? ORDER BY affinity DESC",
                    (res_a,),
                ).fetchall()
            else:
                rows = self.conn.execute("SELECT * FROM relationships ORDER BY affinity DESC").fetchall()
            return [dict(r) for r in rows]

    def add_notice(self, author: str, content: str, sim_day: int, tick: int):
        with self._lock:
            self.conn.execute(
                "INSERT INTO noticeboard(author, content, sim_day, tick, created_at) VALUES(?, ?, ?, ?, ?)",
                (author, content.strip()[:220], int(sim_day), int(tick), time.time()),
            )
            self.conn.commit()

    def list_notices(self, limit: int = 12) -> list[dict]:
        with self._lock:
            rows = self.conn.execute(
                "SELECT * FROM noticeboard ORDER BY id DESC LIMIT ?", (int(limit),)
            ).fetchall()
            return [dict(r) for r in rows]

    def save_chronicle(self, sim_day: int, headline: str, summary: str, poem: str = ""):
        with self._lock:
            self.conn.execute(
                "INSERT INTO chronicles(sim_day, headline, summary, poem, created_at) VALUES(?, ?, ?, ?, ?) "
                "ON CONFLICT(sim_day) DO UPDATE SET headline=excluded.headline, summary=excluded.summary, "
                "poem=excluded.poem, created_at=excluded.created_at",  # keeps image_path
                (int(sim_day), headline[:160], summary[:1200], poem[:400], time.time()),
            )
            self.conn.commit()

    def list_chronicles(self, limit: int = 14) -> list[dict]:
        with self._lock:
            rows = self.conn.execute(
                "SELECT * FROM chronicles ORDER BY sim_day DESC LIMIT ?", (int(limit),)
            ).fetchall()
            return [dict(r) for r in rows]


    # ---- projects / rituals / residents admin
    def query(self, sql: str, args: tuple = ()) -> list[dict]:
        with self._lock:
            return [dict(r) for r in self.conn.execute(sql, args).fetchall()]

    def execute(self, sql: str, args: tuple = ()):
        with self._lock:
            self.conn.execute(sql, args)
            self.conn.commit()
