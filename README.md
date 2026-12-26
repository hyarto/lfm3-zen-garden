# 🪨 Zen Garden (`lfm3-zen-garden`)

An always-on, local **2B-model autonomous Zen Garden & miniature emergent society** running natively on Apple Silicon (**M4 + MLX**) powered by **`LiquidAI/LFM3-VL-2B-MLX-6bit`**.

Instead of using cloud APIs or heavy 70B models that burn tokens and stall out, Zen Garden explores how **a fast, ~1.8 GB local multimodal 2B model running in true parallel batches (`B=6`, ~240 tok/s)** can sustain a living, stateful miniature world 24/7 — complete with raked gravel physics, weather, a wandering calico cat, private inner monologues, nightly memory distillation, **real VLM vision reactions** when the Gardener drops photos into the garden, and optional LAN TTS narration.

---

## Architecture Overview

```
┌──────────────────────────────────────────────────────────────────────┐
│  Apple Silicon (M4 MacBook Air · 16GB RAM · port 18300)              │
│                                                                      │
│  static/index.html ──► garden_server.py (FastAPI + Uvicorn)          │
│                               │                                      │
│                               ▼                                      │
│                        garden_engine.py                              │
│          (7 stateful zones · 6 quirky residents · weather/clock      │
│           · physical state mutations · midnight reflection/chronicle)│
│                       │                  │                           │
│                       ▼                  ▼                           │
│                 garden_db.py       model_runner.py                   │
│             (SQLite WAL store)  (LFM3-VL-2B-MLX-6bit via mlx-vlm:    │
│                                  B=6 batched text + single VLM eye)  │
└──────────────────────┬───────────────────────────┬───────────────────┘
                       │ (optional LAN hooks)      │
                       ▼                           ▼
         Image Feed Studio (:18090)       Emotion TTS Node (:18090)
        "Drop a live postcard" (VLM)     "Read Chronicle / Speech aloud"
```

### Key Files
- `model_runner.py` — `LFMRunner` wrapping `mlx-vlm` (`batch_generate` with `enable_thinking=False` patch for ~240+ tok/s `B=6` text ticks, plus `generate` for single-image multimodal vision).
- `garden_db.py` — SQLite WAL persistence (`zones`, `residents`, `items`, `events`, `memories`, `relationships`, `noticeboard`, `chronicles`, `world_kv`).
- `garden_engine.py` — Core world simulation loop (`step_once`), physical action resolver, natural weather/cat drift, anti-cliché zone-aware prompting, and midnight memory reflection + Daily Chronicle writer.
- `garden_server.py` — FastAPI backend serving the live Web UI, REST APIs, Gardener interventions (drop items/photos, pull postcards, change weather, ring temple bell, pin notes), and LAN TTS proxy.
- `static/index.html` + `static/scene.js` — zero-asset painterly `<canvas>` garden (ink-wash sky, roofed pavilions, koi pond, raked sand, walking robed residents, lantern-lit nights, seasons/weather, collision-avoiding speech bubbles) plus the Soul Inspector UI.

---

## Quick Start (Apple Silicon)

```bash
# 1. Create native ARM64 Python 3.12 virtualenv
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python mlx mlx-vlm fastapi uvicorn python-multipart pillow modelscope

# 2. Download LiquidAI/LFM3-VL-2B-MLX-6bit (from ModelScope or HuggingFace)
.venv/bin/python -c '
from modelscope import snapshot_download
snapshot_download("LiquidAI/LFM3-VL-2B-MLX-6bit", local_dir="./models/LFM3-VL-2B-MLX-6bit")
'

# 3. Launch server on :18300
.venv/bin/uvicorn garden_server:app --host 0.0.0.0 --port 18300
```

### Environment Variables
| Variable | Default | Description |
|---|---|---|
| `ZEN_MODEL_PATH` | `./models/LFM3-VL-2B-MLX-6bit` | Local MLX model directory |
| `ZEN_DB_PATH` | `./data/garden.sqlite3` | SQLite WAL database path |
| `FEED16_URL` | `http://192.168.124.16:18090` | Optional LAN image feed for postcard drops |
| `TTS15_URL` | `http://192.168.124.15:18090` | Optional OpenAI-compatible `/v1/audio/speech` TTS server |

---

## Performance Snapshot (M4 MacBook Air, 16 GB)
- Model load: `~0.54s`
- Metal memory footprint: `~1.8 – 2.0 GiB` peak
- 6-resident parallel tick (`B=6`, non-thinking): `~240–258 tok/s` (`~1.6–4.5s` wall time per world tick)
- Single multimodal Vision inspection (`LFM3-VL-2B`): `~1.4s`

---

## Develop without Apple Silicon

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt -r requirements-dev.txt
.venv/bin/python -m unittest discover -s tests          # no MLX, no weights, temp DBs only
ZEN_BACKEND=mock ./start_garden.sh                      # full server + UI with a scripted fake model
.venv/bin/python eval_emergence.py --ticks 100 --backend mock
```

The `mock` backend checks plumbing, not model quality: its emergence metrics are meaningless.

### More environment variables
| Variable | Default | Description |
|---|---|---|
| `ZEN_BACKEND` | `mlx` | `mlx`, `mock`, or `openai` |
| `OPENAI_BASE_URL` / `OPENAI_API_KEY` / `ZEN_REMOTE_MODEL` | local | used by the `openai` backend |
| `ZEN_REMOTE_EXTRA_BODY` | `{}` | JSON merged into each request, e.g. `{"chat_template_kwargs":{"enable_thinking":false}}` |
| `ZEN_REMOTE_RPM` | `0` (off) | stay under a requests-per-minute quota; `Retry-After` on 429 is always honoured |
| `ZEN_THINKING` | `0` | `1` = thinking mode for first-sight vision and the chronicle (verify on device) |
| `ZEN_DIALOGUE_TURNS` | `2` | reply turns per conversation; `0` disables |
| `ZEN_SNAPSHOT_EVERY` | `0` | every N ticks a resident looks at a rendered picture of its zone |
| `SKY_CAM_URL` / `ZEN_SKY_EVERY` | off / `18` | optional webcam still for the Sky Mirror |
| `ZEN_PORT` | `18300` | port used by `start_garden.sh` |

### Newer endpoints
`GET /api/stream` (SSE) · `POST /api/gardener/whisper` · `POST /api/gardener/command` ·
`POST /api/residents` · `DELETE /api/residents/{id}` (guests only) ·
`GET /api/history/range|tick/{tick}|highlights` · `GET /api/export/day/{day}?fmt=md|html`

Auto-start on macOS: see `deploy/com.zengarden.plist`. Like the original API, these endpoints have no
authentication — keep the server on a trusted LAN.

## Wave 2
| Feature | How to use it |
|---|---|
| Illustrated Chronicle | Each Daily Chronicle is painted by Qwen-Image (background thread), shown in the 日报 card and zine, then pinned to the Gallery Easel next morning for LFM3-VL to critique |
| Mysteries | Start on their own from day 2, or from 探索 → 花园谜案; solved ones become Garden Legends |
| Crafting & ecology | Lasting rain grows moss and lotus, wind piles leaves; pine-needle tea, a new wind chime, Moqian's Book of Garden Rumors |
| Cluster Sync | 探索 → 集群气象站 (off by default): load/temperature → weather, every +500 feed pictures → a postcard |

| Variable | Default | Description |
|---|---|---|
| `QWEN_IMG_URL` | `http://192.168.124.16:18080/v1/images/generations` | chronicle illustrator; **on by default**, `off` disables |
| `CLUSTER_URL` | `http://192.168.124.16:18099/api/cluster` | telemetry polled every 60 s while Cluster Sync is on |

New endpoints: `POST /api/gardener/mystery {"key": ""}` · `POST /api/control/cluster {"enabled": true}`

## Resident profiles and goals

In **👤 居民档案**:

- **✏️ 编辑档案** changes names, role, personality, quirk and colour of any resident (zh and en are stored
  separately; the model reads the one matching the current language). An edited personality replaces the built-in
  rotating facets and personal projects of an original resident. **↺ 恢复原设定** puts the seed profile back.
- **＋ 新居民** invites a resident with a full profile and, optionally, a first goal (at most 10 residents).
- **🎯 设置目标** gives a resident a goal and a purpose. It goes into every prompt and replaces their own project.
  Tie it to an action or a place and code counts the progress; leave it open and you decide when it is done.

`PATCH /api/residents/{id}` · `POST /api/residents/{id}/reset` · `GET /api/goal_options` ·
`POST /api/residents/{id}/goal {"title","purpose","action","zone_id","target"}` ·
`POST /api/residents/{id}/goal/finish {"status":"done|dropped"}`

## Wave 3 — maps and jobs

Three maps (switch above the canvas): the **Zen Garden**, the **Foothill Town** (山下町) and the **Back Mountain** (后山).

The town has four distinct shopfronts, a paved square, a canal with ducks and a water mill, a vegetable plot and animals;
the mountain has layered snow peaks, a waterfall and stream, the quarry derrick, a star terrace, a hot spring and wildlife.
Both follow time of day, weather and season (lamps at night, puddles in rain, snow in winter).
The six seed residents have jobs there. Guests and custom residents do not.

| Resident | Workplace | Shift |
|---|---|---|
| Chamian | Town Tea Shop | 07:00–10:00 |
| Shizhou | Stone Yard | 08:00–11:00 |
| Moqian | Print Shop | 09:00–12:00 |
| Shuyu | Fishmonger's | 13:00–16:00 |
| Fengling | Workshop | 13:00–16:00 |
| Xingchi | Stargazing Terrace | 20:00–23:00 |

Each has a shift on two days out of three. On shift the model gets a short closed-choice question:
away from the post `go_to_work` / `skip_work` / `play_hooky` (翘班), at the post `work` / `slack_off` / `nap`.
Code adds one mood line (keen or tempted, from each resident's laziness, energy and hunger).
Code decides what follows (numbers live at the top of `work.py`):

| Shift verdict | Reputation | Pay (of 12) |
|---|---|---|
| diligent (half or more of the ticks worked) | +6, bonus 8 coins every 3rd in a row | 12 |
| slacker | −3 | 7 |
| lazy (mostly napping) | −8 | 3 |
| called off (`skip_work`) | −6 | 0 |
| played hooky / never arrived | −14, the boss pins a note | 0 |

Hours actually worked are never paid below their share. An explicit `work` at the post beats a stray `MOVE`.

Also: slacking or napping at the post risks being caught (−4). Reputation under 30 halves the pay; at 0 the resident is
suspended for two days. Living costs 6 coins at midnight, or the resident goes hungry. Work drains energy, naps and free
time restore it. Rich residents buy cakes. Unworked jobs pile up crates beside the workplace.

The **💼 工作** tab shows wallets, reputation, today's tally and the ledger, with three Gardener orders
(催工 / 放假 / 打赏), also available as `POST /api/gardener/work {"resident_id": "...", "order": "urge|holiday|bonus"}`.

## Roadmap & Ideas
See **[ROADMAP.md](./ROADMAP.md)** for our curated design backlog across UI/Art direction, Agent Architecture & Long-Horizon Emergence, Multimodal Vision Loops, Ambient Soundscapes, and Platform Engineering!

## Wave 6 — touch the world

All three maps have clickable scenery (45 objects): ring the bronze bell, feed the koi, shake the old pine, pet Mochi,
wake the yellow dog, fish the mountain stream. Hover shows what a thing is; a counter at the bottom right tracks what you
have found. Pokes are real: residents in that zone notice on their next turn, and some objects drop an item they can pick up.

New endpoint: `POST /api/gardener/interact {"prop": "g_bell"}` (ids in `props.py`).
The garden itself was repainted (`static/garden.js`); the town and mountain gained passers-by and many small details.
