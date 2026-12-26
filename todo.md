# todo.md — lfm3-zen-garden task board (cross-session memory)

> Read `AGENTS.md` first (invariants), then this file. Source of ideas: `ROADMAP.md`.
> Rule: small step → test → tick the box → commit → push. Keep the **Session log** current.

Legend: `[ ]` open · `[x]` done & tested off-device · `[M4]` needs real Apple Silicon / LAN verification

## P0 — Foundation
- [x] F1 Pluggable model backend (`mlx` default, `mock` for Linux/CI, `openai` remote) (R5.2)
- [x] F2 Test suite runnable without MLX (`tests/`)
- [x] F3 Fix runner deadlock (`generate_*` → `load_model` re-takes non-reentrant lock)
- [x] F4 Fix action keyword false positives (`cat` in "locate", `pet` in "carpet", `drop` in "raindrops")
- [x] F5 Manual chronicle must not add duplicate resident memories

## P1 — Engine / agents (Track 2)
- [x] E1 Eval harness `eval_emergence.py` (R5.4)
- [x] E2 Anti-repetition guard + environmental micro-events (R2.5)
- [x] E3 Episodic memory retrieval: recency + salience + relevance (R2.2)
- [x] E4 Gossip propagation (R2.2)
- [x] E5 Conversation micro-loop (R2.1)
- [x] E6 Adaptive thinking on special moments (R2.4)
- [x] E7 Personal projects + rituals (R2.3)
- [x] E8 Resident studio: custom residents & travelling visitors (R2.6)

## P1 — Platform / API (Track 5, 1, 4)
- [x] A1 SSE push `GET /api/stream` with polling fallback (R1.2)
- [x] A2 Whisper / gift to one resident (R1.3)
- [x] A3 Natural-language `POST /api/gardener/command` (R4.3)
- [x] A4 Markdown / HTML zine export (R5.3)
- [x] A5 launchd plist + portable `start_garden.sh` (R5.3)
- [x] A6 History API for time travel (R1.3)

## P2 — Frontend (Track 1, 4)
- [x] U1 SSE client
- [x] U2 Web Audio soundscape + bell (R4.1)
- [x] U3 Radio mode: auto-narrate via TTS, mood → emotion (R4.2)
- [x] U4 Ambient screensaver mode + mobile layout (R1.3)
- [x] U5 Relationship graph (R1.3)
- [x] U6 Time-travel scrubber (R1.3)
- [x] U7 Seasons, sun/moon arc, lantern glow (R1.1)
- [x] U8 Sand raking trail, stepping-stone paths, held items, cat animations (R1.1)
- [x] U9 Whisper / studio / export controls

## P2 — Vision (Track 3)
- [x] V1 Gallery easel: gather, critique, vote to archive (R3.2)
- [x] V2 Garden snapshot "looking around" (R3.1)
- [x] V3 Sky mirror from optional webcam URL (R3.3)

## Next: verify on the M4 (nothing below has been run against the real model)
- [ ] [M4] `git pull`, back up `data/garden.sqlite3`, run tests, `./start_garden.sh`, check `server.log`
- [ ] [M4] Per-tick wall time and peak memory with the dialogue micro-loop (`ZEN_DIALOGUE_TURNS`)
- [ ] [M4] Prompt length with the added context lines (target ~350–650 tokens)
- [ ] [M4] `ZEN_THINKING=1`: confirm `</think>` appears in output, else it silently falls back
- [ ] [M4] Does LFM3-VL emit `start_ritual:` / `archive` often enough? Tune hints
- [ ] [M4] Run `eval_emergence.py` for a real baseline, then tune micro-event threshold (0.3)
- [ ] [M4] TTS radio mode and postcard drop against the LAN nodes

## Open / partial
- [ ] [M4] Video clip drops (R3.2) — confirm `mlx-vlm` video API for LFM3-VL
- [ ] [M4] Prefix caching / APC (R5.1) — needs real timing on device
- [ ] Art is procedural canvas layering, not the ukiyo-e / isometric redraw in R1.1; no sitting poses or soft shadows
- [ ] Distinct per-resident TTS voices (only mood → emotion today)

## Less loop-prone agents (S3 proposal → S4 implementation)

Causes found in S3: echo guard only compared near-identical own lines; repetition check read SAY only;
`last_thought` fed memory retrieval; one project per resident; a repeated action always succeeded again.
Principle: change the model's input and let code decide; "don't repeat" is weak on 2B.

- [x] L1 Loop score per resident (`loop_score.py`: zone + action + topic words), in `eval_emergence.py`
- [x] L2 Looping → no own thought/words in the recall query; 4-tick memory cooldown; similar reflections/chats stored once
- [x] L3 Graded intervention: hide looped topic from context → withdraw looped action → force a move (W2-2)
- [x] L4 World habituation + thirst/boredom change the offered actions (`world_rules.py`)
- [x] L5 Three rotating projects per resident; quirk in 20% of prompts; action menu shuffled
- [ ] L6 Optional: best-of-N for looping residents; sampling tweaks (verify `mlx-vlm` batch support first)

### Baseline / result
Real model (GGUF Q6_K, CPU), seed 7, 60 ticks = 360 turns, **one run each** (`docs/loop-baseline.json`, `loop-after.json`):

| metric | before | after |
|---|---|---|
| loop_score | 0.467 | 0.352 |
| turns looping (>=0.6) | 25.1% | 6.1% |
| place / action / topic | 0.780 / 0.215 / 0.493 | 0.510 / 0.115 / 0.460 |
| move_rate | 0.089 | 0.286 |
| same action as previous turn | 21.8% | 15.3% |
| futile turns (world says no) | 0% | 23.1% |
| action_validity_rate | 0.511 | 0.267 |
| successful drink_tea | 2 | 2 |

Most of the gain is place and action; **the words barely changed** (topic -0.03, ninth-koi mentions 25 -> 29).
Re-measure after any change to prompts or world rules.

### Open findings (next candidates, not done)
- [x] Topic loops: persona text itself repeats the obsession every tick -> L3 (hide looped topic) or vary persona lines
- [x] Thirst is weak: hint + menu change, but residents rarely drink; say "the pot is cold, brew first" at the pavilion?
- [x] 2B often writes `ACTION: walk_to_<zone>` with `MOVE: stay` (seen before this change too) -> let code move them
- [x] (16% now; still check how it reads on the M4) 23% futile turns: check on the M4 whether this reads as lively or as constant refusal; tune `world_rules.habituate`
- [ ] A second seed to size run-to-run noise

## Session log
- S1: cloned, read docs, created this board. Dev box is Linux x86 (no MLX) → verified with mock backend,
  unit/API tests and headless Chromium. Implemented F1–F5, E1–E8, A1–A6, U1–U9, V1–V3 (first versions).
- S2: task "stronger visuals + improve the agentic loop".
  - Step 1 (done): agentic loop. **Fixed: every offered action id (`rake_sand`, `feed_koi`, …) was a no-op**
    (regex `\b` vs `_`). Added own-last-turn recap + failure feedback, self-echo guard, relationships as
    names+words, conversation transcript + memories, duplicate-note guard, daytime episodic memories.
  - Step 2 (done): `static/scene.js` replaces the flat canvas + `fx.js`. Checked in headless Chromium:
    morning / dusk / rain night / winter mist / autumn, ambient mode, 390px phone, no console errors.
- [ ] [M4] Check the real model uses the failure feedback (MOVE before acting); watch prompt length (~500 tokens now)
- S3: analysed why agents fall into loops and wrote the proposal above. No code changed. 27/27 tests pass (Linux, mock).
- S4: implemented L1, L2, L4, L5 (one commit each, pushed). One commit (L5) was pushed with a syntax error
  and fixed in the next one: **gate `git push` on the test exit code** (`tests && commit && push`, never `;`).
  Measuring without a Mac: official `LiquidAI/LFM3-VL-2B-GGUF` (Q6_K) on llama.cpp CPU, ~26 s/tick on 4 cores:
  `llama-server -m LFM3-VL-2B-Q6_K.gguf --port 8000 -c 8192 -np 4 --jinja --reasoning off --cache-ram 0`
  then `ZEN_BACKEND=openai ZEN_REMOTE_TIMEOUT=600 python eval_emergence.py --ticks 60 --backend openai --seed 7 --db run.sqlite3`
  (without `--cache-ram 0` the server grows past 3.5 GB and swaps). Rescore a saved run: `--score run.sqlite3`.
  GGUF/CPU is not the MLX 6-bit path, so absolute numbers will differ on the M4.
- S5: Wave 2 (W2-1…W2-7), one commit per item, pushed. Linux box: unit/API tests with local fake LAN servers,
  headless Chromium screenshots, real LFM3-VL GGUF for the eval and the chronicle-critique prompt.
  One red commit slipped through again because `unittest | tail && push` takes tail's exit code: use `set -o pipefail`.


## Wave 2 — Self-Referential Art, Mysteries, Ecology & Cluster Barometer (Track 6)
- [x] W2-1 Strip echoed speaker prefixes; walk when ACTION names a zone and MOVE is stay
- [x] W2-2 L3 graded intervention (`intervention.py`), rotating persona facets, thirst hints, one encore before futile; re-measured
- [x] W2-3 Chronicle Illustrator (`illustrator.py`): QWEN_IMG_URL → PNG → card + zine → easel next morning → vision critique
- [x] W2-4 3-clue mysteries (`mysteries.py`), gardener button, Garden Legends
- [x] W2-5 Crafting + ecology (`ecology.py`)
- [x] W2-6 Cluster Sync barometer (`cluster.py`, off by default) + postcard per 500 feed pictures
- [x] W2-7 scene.js: seated postures, action animations, sun/moon shadows, moss/lotus/leaves, clue sparkle

### W2 measurement
Same setup as S4 (GGUF Q6_K on CPU, seed 7, 60 ticks, **one run each**), code at W2-2. `docs/loop-wave2.json`.
Mysteries/ecology (W2-4/5) add context lines and menu entries and are **not** included in these numbers.

| metric | S4 after | W2-2 |
|---|---|---|
| loop_score | 0.352 | 0.325 |
| turns looping | 6.1% | 3.5% |
| place / action / topic | 0.510 / 0.115 / 0.460 | 0.565 / 0.084 / 0.386 |
| move_rate | 0.286 | 0.197 |
| futile turns | 23.1% | 16.1% |
| action_validity_rate | 0.267 | 0.347 |
| unique_line_ratio | 0.893 | 0.972 |
| successful drink_tea | 2 | 16 |

### Next: verify on the M4 / LAN (none of this has run there)
- [ ] [M4] Back up `data/garden.sqlite3`, `git pull`, tests, `./start_garden.sh` (migrates `chronicles.image_path`, adds `legends`)
- [ ] [M4] `.16:18080` Qwen-Image: real response matches `data[0].b64_json`; ~26 s; picture looks right
- [ ] [M4] `.16:18099/api/cluster`: **schema unknown**, parser guesses key names (`cluster.py` `_KEYS`). Turn Cluster Sync on and check 探索 → 集群气象站
- [ ] [M4] Prompt length with mystery + craft lines (target ~350–650 tokens)
- [ ] [M4] Does the model ever pick craft_* / bind_book by itself? (brew/repair with parts at hand also crafts)
- [ ] [M4] Chronicle critique on MLX 6-bit (checked on GGUF: comments start "They drew me…", but stay shallow and similar)
- [ ] Place loop and move_rate got slightly worse; size the noise with a second seed before tuning


## Wave 3 — Multi-map, workplaces and work choices
Task: several maps, workplaces, residents sometimes have a shift and may work, slack (摸鱼), laze (偷懒) or not go, with consequences.
- [x] W3-1 `maps.py`: garden / town (山下町) / mountain (后山); zone→map is code, no DB migration
- [x] W3-2 `work.py`: jobs, shifts, turn classification, settlement (coins, reputation, warning, suspension, hunger)
- [x] W3-3 Engine + prompt + server API wiring, mock backend support, tests
- [x] W3-4 UI: map tabs, new map art, work badges, 工作 tab with gardener orders
- [x] W3-5 Headless browser check, docs (README / AGENTS)

## Wave 4 — Refine multi-map work (verified on a small remote model)
Dev model: `MiniCPM5-2B` on the AMD cloud (OpenAI-compatible), a stand-in of similar strength; the owner re-tests on MLX later.
Key comes from the environment only — **never commit it**.
`ZEN_BACKEND=openai OPENAI_BASE_URL=https://developer.amd.com.cn/radeon/api/v1 ZEN_REMOTE_MODEL=MiniCPM5-2B`
`OPENAI_API_KEY=… ZEN_REMOTE_EXTRA_BODY='{"chat_template_kwargs":{"enable_thinking":false}}'` (without it the reply is all reasoning)
Linux without venv: `pip install --break-system-packages --target /tmp/pydeps -r requirements.txt -r requirements-dev.txt; export PYTHONPATH=/tmp/pydeps`
- [x] W4-1 openai backend: `ZEN_REMOTE_EXTRA_BODY`, retry on 429/5xx
- [x] W4-2 `eval_work.py` (real model only on shift turns), `ZEN_REMOTE_RPM`, work metrics in `eval_emergence.py`
- [x] W4-3 Shift turns get a closed-choice prompt; `play_hooky` added (before: 1 of 14 away turns chose to go to work)
- [x] W4-4 Phone map bar, live shift status on 工作 cards, hooky badge
- [x] W4-5 Fix: turning up after calling off was still paid 0
- [x] W4-6 Mood line chosen by code, clearer nap cost, diligent = half the shift (numbers: `docs/work-eval.json`)

### Open (next candidates)
- [ ] [M4] `python eval_work.py --calls 40 --lang zh`: does LFM3-VL follow the closed list, and is the work/slack/nap mix similar?
- [ ] [M4] One full day in the UI: verdict mix, suspension, hunger
- [ ] A skip/hooky decision lasts the whole shift unless the resident wanders back or the Gardener urges; confirm it feels right
- [ ] The AMD free quota (4 req/min) is too small to run the live garden: 6 residents = 1.5 min per tick

## Session log (cont.)
- S6: refined Wave 3/4 on `MiniCPM5-2B` (AMD). Linux, mock + real remote model, headless Chromium (desktop + 390px).
  The model is a stand-in: nothing here has run on MLX yet.


## Wave 5 — Town and mountain art overhaul (画质 + 元素 + polish)
Task: bring 山下町 and 后山 up to (and past) the garden's quality, with many more map elements.
Plan: split art into `static/mapkit.js` (shared brushes) + `static/town.js` + `static/mountain.js`;
layered pipeline in `scene.js` for non-garden maps (sky → sun/moon → cached ground → animated water →
y-sorted props + residents → weather → night tint → glow). No backend/prompt changes; anchors unchanged.
- [x] W5-1 mapkit + render layers (sky/back/animate/glow hooks, full-height night tint)
- [x] W5-2 town: four distinct shops, paved plaza, canal + bridge + watermill, props, animals, night glow
- [x] W5-3 mountain: layered peaks, waterfall + stream, quarry, terrace, gate, onsen, wildlife
- [x] W5-4 check seasons × phases × weather + phone, fps, console errors
- [x] W5-5 docs (AGENTS / README)
Screenshot recipe (no Mac): mock server on :18300, then headless Chromium with `/api/state` rewritten
(phase / weather / sim_day / resident zones) and `/api/stream` aborted; set `window.curMap`.

## Session log (Wave 5)
- S7: Wave 5 done on Linux (mock backend, headless Chromium: day / dawn / dusk / night, rain, winter, autumn,
  390px phone; no console errors, ~50-60 fps). `static/maps.js` replaced by `mapkit.js` + `town.js` + `mountain.js`.
  Also: bigger name tags / place labels on phones (all maps), short fade on map switch. 91/91 tests pass.
- [ ] [M4] Check frame rate / fan noise in Safari on the Air with the town and mountain open
- [ ] Ideas: bring the garden up with the same mapkit (it now looks plainest at the edges); clickable scenery

## Wave 6 — Garden texture, interactive scenery, town/mountain polish
Task: richer garden art; many more small objects and clickable elements on all maps; polish town and mountain.
Plan (one commit + push each). Code decides what a click does; no new resident action ids.
- [x] W6-1 backend: `props.py` (clickable objects -> micro-event residents see, items, zone state, per-tick cooldown), `POST /api/gardener/interact`, tests
- [x] W6-2 `static/props.js`: hover / click / particles / discovery counter + new objects on all three maps
- [x] W6-3 `static/garden.js`: repaint the garden (ground, paths, wall, trees, pond, buildings) with mapkit brushes
- [x] W6-4 town / mountain polish: `static/details.js` (passers-by, forecourts, flags, leaping fish, fireflies), new bamboo grove, 6 more clickables
- [x] W6-5 check day/night/rain/winter/phone, console, fps; docs (AGENTS / README)

### Next (verify on the M4)
- [ ] [M4] Do residents actually mention what the Gardener poked (the `Just now:` line)? Tune lines in `props.py`
- [ ] [M4] Dropped finds are capped at 2 per zone (`origin='prop'`); they never expire - check they don't get stale
- [ ] [M4] Safari frame rate / fan noise with the richer art (headless Chromium: 60 fps on all three maps)

## Session log (Wave 6)
- S8: Linux, mock backend + headless Chromium (desktop, 390px, dusk rain, winter, autumn night). All clickables hit on
  desktop and phone width, no console errors, 60 fps. Not run against a real model. `pkill -f uvicorn...` from the same
  command line kills its own shell: restart the dev server from a script file.

## Wave 7 — Editable profiles, new residents, goals
Task: 居民档案允许编辑；允许增加新的居民；为居民设置目标/目的。
Plan (one commit + push each). Trap found: seed residents' prompt persona comes from `intervention.FACETS`,
not the DB — an edited profile must bypass it.
- [x] W7-1 backend: edit profile (`residents.py`, `PATCH /api/residents/{id}`), edited persona reaches the prompt, tests
- [x] W7-2 backend: create with the full profile (zh/en, role, quirk), unique names, tests
- [x] W7-3 backend: goals (`goals.py`, `goals` table, prompt line, progress counted by code), tests
- [x] W7-4 UI: `static/profile.js` in 居民档案 (edit / new resident / goals)
- [x] W7-5 headless browser check, docs (README / AGENTS)

### Next (verify on the M4)
- [ ] [M4] Back up `data/garden.sqlite3`, `git pull`, tests, restart (adds `residents.persona_edited`, table `goals`)
- [ ] [M4] Does LFM3-VL follow the goal line (`MOVE:` then `ACTION:`)? Tune `goals.WALK_CHANCE` (0.35) and wording
- [ ] [M4] Watch loop_score with goals on: goal actions skip habituation
- [ ] Ideas: goals in the chronicle prompt; goal hint on shift turns; raise `residents.MAX_RESIDENTS` if M4 keeps up

## Session log (Wave 7)
- S9: Linux, mock backend, 111 unit/API tests, headless Chromium (desktop + 390px; create, edit, goal, reset,
  retire). **Not run against a real model.** Test deps: `pip install --target /tmp/pydeps -r requirements.txt -r requirements-dev.txt`.

## Wave 8 — Agent loop audit (bugs and latent traps)
Method: read the loop, reproduce each suspect, fix, add a test, push one by one; real ticks on `MiniCPM5-2B`
(AMD, 4 req/min) and on `LFM3-VL-2B` Q6_K GGUF (llama.cpp CPU, ~60 s/tick, with vision), raw replies logged.
- [x] W8-1 one bad request / picture / midnight retry no longer loses or stalls the tick
      (a corrupt or unsupported picture used to freeze the garden for good)
- [x] W8-2 parser: markdown labels, one-line replies, zone names in MOVE, `（SILENT）`; copied menu slots ignored
      (LFM3-VL really copies `pin_note:<贴纸条>`); "admire the place" no longer drops what you carry
- [x] W8-3 extra context was inserted inside any text containing 规则; gossip rewrote "someone" to "sometwo"
- [x] W8-4 pokes made during generation were never seen; 催工 did nothing to a resident playing hooky
- [x] W8-5/6 zh: 12 town/mountain actions never counted as repeats; 捡石子 picked up whatever lay there
- [x] W8-7 wage treats piled up without limit
- [x] W8-8 repeated gallery verdicts; English action details in zh prompts
- [x] W8-9 chronicle poems were dropped (both models write them on the lines below `POEM:`)
- [x] W8-10 a failed model load stopped the background loop forever; whisper newlines

### Known traps, not changed (design choices for the owner)
- [ ] `_step_lock` is held during generation: whisper / goal / profile / urge requests wait for the whole tick
      (fine at M4 speed, ~1 min with a slow backend)
- [ ] Loop score tolerates staying put: two actions taken in turns stay under 0.6, so nobody is moved and the
      boredom hint ("MOVE to …") is mostly ignored by 2B models
- [ ] Habituation counts an action across places: the first `stretch` somewhere new can already be futile
- [ ] Different residents repeat each other's short lines (echo guard only compares a speaker's own lines)
- [ ] Weather, clock phase and some zone state values are English inside Chinese prompts
- [ ] No auth on `/api/*` and the server binds 0.0.0.0: anyone on the LAN can steer the garden
- [ ] [M4] Pull, run tests, restart. Check one midnight: chronicle card shows the poem

## Session log (Wave 8)
- S10: Linux (no MLX). 111 -> 141 tests. Real-model ticks on MiniCPM5-2B and LFM3-VL-2B GGUF (CPU), plus a live
  uvicorn run against the latter. Nothing was run on MLX. One of my own fixes (W8-8) was shadowed by a later
  assignment and passed the tests; the live run caught it. Gotcha: `pkill -f <pattern>` in a compound command
  kills its own shell.
