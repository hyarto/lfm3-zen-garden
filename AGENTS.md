# AGENTS.md — Developer & Coding Agent Guide for `lfm3-zen-garden`

Welcome! This file gives AI coding agents and human contributors the exact environment facts, MLX/LFM3 pitfalls, architectural invariants, and verification workflow needed to build features cleanly on **`lfm3-zen-garden`** without breaking the live garden.

See **[README.md](./README.md)** for overview and **[ROADMAP.md](./ROADMAP.md)** for the curated feature backlog.

**Cross-session memory: [todo.md](./todo.md)** — task status and session log. Read it before starting; update and push it after each step.

---

## 1. Environment & Directory Rules (Apple Silicon M4)

- **Host**: Apple M4 MacBook Air (`arm64`, 16 GB unified memory), project root `/Users/reolink/zen-garden/`.
- **Workspace hygiene**: Keep ALL project files, scripts, tests, and data strictly inside `/Users/reolink/zen-garden/`. Never place temporary files in `~`.
- **CRITICAL — Use the ARM64 venv Python, NOT `/usr/local/bin/python3`**:
  - `/usr/local/bin/python3` on this machine may resolve to Rosetta `x86_64`.
  - Always invoke **`/Users/reolink/zen-garden/.venv/bin/python`** (native `arm64`, Python 3.12.13, `mlx==0.33.0`, `mlx-vlm==0.8.6`, `fastapi`, `uvicorn`, `pillow`).
- **Model weights**: Local copy at `./models/LFM3-VL-2B-MLX-6bit` (`~1.72 GiB`). Excluded by `.gitignore` — never commit weights, SQLite files (`data/`), or logs (`server.log`).
- **Never commit secrets or tokens** (no API keys, GitHub tokens, or hardcoded credentials in code or `.git/config`).

---

## 2. Architecture & File Ownership

```
model_runner.py   — Thread-safe MLX Metal wrapper for LFM3-VL-2B (B=6 text + single-image vision)
garden_db.py      — SQLite WAL persistence (zones, residents, items, events, memories, relationships, notices, chronicles)
garden_engine.py  — World loop, clock/weather/cat physics, zone-aware prompting, action parser, midnight reflection
garden_server.py  — FastAPI HTTP server (:18300), Gardener intervention APIs, LAN Feed/TTS bridges
static/index.html — Zero-build HTML5 Canvas + UI (can be split into static/*.js & static/*.css as it grows)
start_garden.sh   — Clean background launcher (writes server.pid and server.log)
```

---

Added since the MVP:

```
runner_backends.py — mlx | mock | openai backend factory (import MLX only via create_runner)
residents.py       — RosterMixin: profile validation, create / edit / restore / retire
goals.py           — GoalMixin: Gardener goals (prompt line, walk nudge, progress counted by code)
static/profile.js  — 居民档案 view, edit / new-resident / goal dialogs (replaces loadSoul)
agent_mind.py      — retrieval, gossip, micro-events, projects, rituals (pure Python)
loop_score.py      — "is this resident stuck?" metric, used by the engine and eval_emergence.py
world_rules.py     — habituation (repeats stop working) + thirst/boredom → offered action menu
engine_social.py   — SocialMixin: dialogue, whisper, studio/visitors, gallery votes, periodic vision
garden_api.py      — newer endpoints incl. SSE; garden_command.py / garden_export.py helpers
snapshot.py        — Pillow zone renderer for self-vision
intervention.py    — L3: hide looped topics / withdraw actions / force a move; rotating persona facets
illustrator.py     — chronicle → Qwen-Image (background thread) → Gallery Easel
mysteries.py       — MysteryMixin: 3-clue mysteries → `legends` table
ecology.py         — EcologyMixin: moss / lotus / leaves + crafting recipes
cluster.py, feed.py — optional Cluster Sync barometer; .16 Feed postcards
tests/fakes.py     — local HTTP stand-ins for the LAN services
maps.py            — map list, town/mountain zones; zone→map is code (no DB column)
work.py            — jobs, shifts, settlement (pure rules), the shift prompt + WorkMixin; work actions bypass habituation/loop checks
eval_work.py       — real-model check of shift choices only (other turns are mocked to save quota)
static/mapkit.js   — shared brushes (roofs, trees, rocks, water, sprite cache); load first
static/town.js, mountain.js — art + anchors for 山下町 / 后山 (load before scene.js); static/work.js — map bar, 工作 tab
static/garden.js   — garden art (window.ZEN_GARDEN: sky / background / animate / scene), same brushes as town and mountain
static/details.js  — ambient life on town / mountain (passers-by, flags, leaping fish); wraps their map hooks
props.py + static/props.js — clickable scenery: props.py decides the effect, props.js has position, art, hit circle
static/scene.js    — the whole canvas renderer (replaces window.drawGarden / updateTargets; 880x540 logical, HiDPI)
static/audio.js, explore.js, explore.css — UI layers that wrap functions in index.html
eval_emergence.py  — headless metrics;  tests/ — MLX-free unit + API tests
```

Off-device (Linux/CI): `python -m unittest discover -s tests`, then `ZEN_BACKEND=mock ./start_garden.sh`.
Bump `engine.version` after any visible state change so SSE clients refresh.

---

## 3. Hard Technical Invariants & Pitfalls (MUST FOLLOW)

### A. `mlx-vlm` + `LFM3-VL-2B` Gotchas
1. **Never pass `temperature=` or `enable_thinking=` directly to `mlx_vlm.batch_generate()`**:
   - `BatchGenerator.__init__` rejects `temperature` and `enable_thinking`.
   - Always pass `sampler=make_sampler(temp=..., top_p=...)` instead.
2. **Preserve the `_THINK_CTX` hook in `model_runner.py`**:
   - `mlx_vlm.batch_generate` calls `apply_chat_template` internally without exposing `enable_thinking`.
   - `model_runner.py` wraps `mlx_vlm.generate.ar.apply_chat_template` so normal resident ticks run with `enable_thinking=False` (`~240+ tok/s`, ~1.6–4.5s for 6 residents), while special moments can explicitly pass `enable_thinking=True`.
   - **Do NOT pre-apply `apply_chat_template` to strings passed into `LFMRunner.generate_batch_text()`** (double-wrapping breaks the chat template and forces runaway thinking).
3. **Serialize ALL Metal GPU calls through `LFMRunner._lock`**:
   - Concurrent Metal graph submissions from FastAPI worker threads + background simulation loop will crash MLX streams.
   - Always call `mx.clear_cache()` after generation batches to keep peak unified memory flat around `1.8 – 2.1 GiB`.
4. **Vision inputs (`generate_vision`)**:
   - Convert `.webp` or arbitrary uploads to local `.png` / `.jpg` (max ~512px) via Pillow before passing `image=[path]` to `mlx_vlm.generate`.

### B. Designing Prompts for a 2B Model
1. **Prefer structured plaintext over strict JSON** for creative resident turns (`THOUGHT:` / `MOVE:` / `ACTION:` / `SAY:`). Small 2B models have far richer voice and fewer parse failures without JSON syntax overhead.
2. **Keep resident prompts compact (~350–650 tokens)** and list only **zone-appropriate actions** so residents don't hallucinate out-of-place actions (e.g., raking sand while standing at the koi pond).
3. **Preserve `SAY: SILENT`** so residents remain quiet when alone or contemplative — constant forced dialogue quickly becomes repetitive.
4. **Support both `en` and `zh` modes** cleanly whenever adding new prompt fields or UI labels.

5. **Action ids contain `_`**, which regex `\b` treats as part of the word. Always match through `action_is()` (it normalises `_`), and add any new action id offered in the prompt to `tests/test_loop.py`.
6. **Keep the observe→act→feedback loop closed**: the prompt carries the resident's own last action/line and why a failed action failed (`agent_mind.recap`, `outcome:<id>` in kv).

7. **Never tell a 2B model "don't repeat" when code can decide.** Repeats become `futile_<kind>` events; the
   world's reply goes to `outcome:<id>` only, never into `last_action` (neighbours would parrot it).
   New offered actions need an entry in `world_rules.offered_key` if they are not free-form `observe` actions.
9. **A model call can fail or take a minute.** In `step_once`: nothing that depends on a reply is written before
   generation succeeded; zones and items are re-read afterwards; post-tick extras go through `_optional`; a
   resident without a reply skips the turn. Make any new pre-generation step safe to run twice.
10. **New menu entry or action keyword:** check the zh label too (it must resolve to the same `action_key`, and
    must not match another verb in `ACTION_PATTERNS`, as 捡石子 once matched 捡).

**Profiles and goals** (`residents.py`, `goals.py`, `static/profile.js`):
- The prompt persona of the six seed residents comes from `intervention.FACETS`, not the DB. `residents.persona_edited`
  (bit 1 en, bit 2 zh) switches a language to the DB text; do the same for anything else keyed on seed ids.
- Profile fields are collapsed to one line (`residents.clean_profile`): prompts are line-based.
- A goal line is added *after* the loop filter (it is meant to repeat), and a goal action skips habituation
  (not physical limits such as a cold pot). Shift prompts do not carry the goal: the job comes first.
- A new goal action goes in `goals.ACTIONS`; free-form ones also need a pattern in `_EN_OBSERVE`.

**Shift turns use their own prompt** (`WorkMixin.shift_prompt`): a closed list of ids, shuffled, plus one mood line
chosen by code (ready / tempted). Do not fold it back into the garden prompt: there a 2B model ignored its shift.
Every id in `AT_POST` / `AWAY` must be understood by `work_intent` (tested in `tests/test_work.py`).

A new zone needs: an entry in `maps.py` (zone, actions, map) and anchors/labels/art in `static/town.js` or `mountain.js`.
   The prompt lists only the current map, one hub per other map and the workplace — keep it that way.

8. **Measure before and after** prompt/world changes: `eval_emergence.py --seed 7 --db run.sqlite3` (see todo.md S4).

### C. Database Backwards Compatibility (`garden_db.py`)
- The live SQLite DB at `data/garden.sqlite3` runs in `WAL` mode under `self._lock` (`threading.RLock()`).
- **Never destroy or wipe `data/garden.sqlite3`** during feature work.
- If adding new columns to existing tables, write idempotent migrations inside `_init_schema()` by checking `PRAGMA table_info(<table>)` before running `ALTER TABLE ... ADD COLUMN ... DEFAULT ...`.
- For new tables, always use `CREATE TABLE IF NOT EXISTS ...`.

### D. Frontend & API Rules (`static/` & `garden_server.py`)
- Keep all existing REST endpoints backwards-compatible:
  - `GET /health`, `GET /api/state`, `GET /api/events`, `GET /api/residents/{id}`
  - `POST /api/control/speed`, `/api/control/lang`, `/api/control/weather`, `/api/control/step`
  - `POST /api/gardener/bell`, `/note`, `/drop_item`, `/drop_photo`, `/drop_from_feed`
  - `POST /api/chronicle/now`, `POST /api/tts/speak_wav`
- **No broken HTML inline event handlers**: Never interpolate arbitrary LLM text into `onclick='...'` strings (apostrophes like `Garden's` break the HTML attribute!). Use index lookups (`data-idx`, `onclick="fn(0)"`) or DOM event listeners.
- **No heavy build toolchains required**: Keep the frontend directly servable by FastAPI from `static/` (vanilla JS/CSS or self-contained ES modules) so `./start_garden.sh` always works with zero `npm build` step, and avoid external CDN dependencies that fail on an offline LAN.

**Adding a clickable object**: one `P('id', map, x, y, ...)` in `static/props.js` and one entry with the same id in
`props.py` (`tests/test_props.py` checks the two match and that the zone is on that map). `(x, y)` is the foot;
`r` / `lift` set the hit circle; give `draw` only for new objects. Keep them off the standing spots. The effect
reaches residents through the one-slot `micro_event` line (once per tick per object) - do not add action ids for it.
Script order matters: mapkit → town → mountain → garden → details → props → scene.

**Map art contract** (`window.ZEN_MAPS.<id>`): `sky` + `background` are cached per phase / season / weather;
`animate` runs under residents, `scene` returns `[sortY, draw]` sorted with them, `glow` runs after the night tint.
Put rich static structures in `ZK.sprite(...)` (keyed by name + dpr + season; add anything else the art depends on
to the key). Art must never depend on `Math.random` per frame. Keep the standing spots (anchor ±100 x, +0..75 y)
free of props drawn in front of them.

Checking art without a Mac: mock server, headless Chromium, rewrite `/api/state` (phase, weather, `sim_day`,
resident zones), abort `/api/stream`, set `window.curMap`, screenshot `#gardenCanvas`. Look at day, night, rain,
winter and a 390px phone.

### E. Optional LAN Integrations (Must Fail Gracefully)
- **`FEED16_URL`** (`http://192.168.124.16:18090`): Optional 24h image feed used by `/api/gardener/drop_from_feed`.
- **`TTS15_URL`** (`http://192.168.124.15:18090`): Optional OpenAI-compatible emotion TTS (`POST /v1/audio/speech` with `{"input", "voice": "march7", "emotion": "auto"|"warm"|..., "response_format": "wav", "stream": false}`).
- If either LAN node is offline, return a clean HTTP `502` on that specific endpoint and NEVER block or crash the core garden simulation.

---

**Remote small model (no Mac)** — any OpenAI-compatible server; keys come from the environment, never from files in the repo:

```bash
export ZEN_BACKEND=openai OPENAI_BASE_URL=... OPENAI_API_KEY=... ZEN_REMOTE_MODEL=MiniCPM5-2B
export ZEN_REMOTE_EXTRA_BODY='{"chat_template_kwargs":{"enable_thinking":false}}'   # reasoning models
export ZEN_REMOTE_RPM=4                                                            # if the quota is small
python eval_work.py --calls 40 --backend openai --log /tmp/work.jsonl
```

Gate commits on the real test exit code: `set -o pipefail` if you pipe the test output
(`unittest | tail && git push` pushes a red build).

## 4. Implementation & Verification Checklist

Before finishing any task or committing changes, ALWAYS run this verification sequence:

```bash
cd /Users/reolink/zen-garden

# 1. Syntax & import check (ARM64 venv)
.venv/bin/python -m py_compile model_runner.py garden_db.py garden_engine.py garden_server.py

# 1b. Unit + API tests (mock backend, temp DBs)
.venv/bin/python -m unittest discover -s tests

# 2. If you touched DB/parser/engine logic, test against a temp DB first (never pollute live data!)
.venv/bin/python -c '
import tempfile, os
from garden_db import GardenDB
from garden_engine import parse_resident_reply
p = os.path.join(tempfile.gettempdir(), "test_zen.sqlite3")
db = GardenDB(p)
print("DB OK, residents:", db.count_residents())
print("Parse OK:", parse_resident_reply("THOUGHT: hi\nMOVE: koi_pond\nACTION: feed_koi\nSAY: SILENT", {"koi_pond","sand_court"}, "sand_court"))
os.remove(p)
'

# 3. Restart service cleanly & confirm healthy startup
./start_garden.sh
sleep 3
curl -sf http://127.0.0.1:18300/health && echo ""

# 4. Run 1 live tick and confirm zero tracebacks in server.log
curl -sf -X POST http://127.0.0.1:18300/api/control/step | head -c 400 && echo ""
tail -n 30 server.log | grep -iE "traceback|error|exception" || echo "NO_ERRORS"
```

---

## 5. How to Pick Tasks from `ROADMAP.md`

When asked to implement a feature from `ROADMAP.md`:
1. Keep changes **focused and self-contained** (one track item per PR/commit).
2. Read the exact files you will modify before editing.
3. Preserve the tranquil, minimalist aesthetic and keep M4 unified RAM under ~3 GB and per-tick wall time snappy.
4. Update `README.md` / `ROADMAP.md` checkboxes if you add new endpoints, env vars, or complete a milestone.

