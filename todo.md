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

## Proposal: less loop-prone agents (S3, discussion only — NOT implemented, await owner go-ahead)

Causes seen in code (probed with the real `agent_mind` functions, **not** with the real model):
- `is_echo` only compares SAY with the speaker's own recent SAY; a paraphrase scored 0.12 (threshold 0.8).
- `_check_repetition` reads SAY only, exact trigrams, garden-wide: 6 same-topic lines scored 0.00; action loops are invisible.
- `last_thought` is part of the memory retrieval query, so a thought pulls back memories that feed the same thought.
- One project per resident; `new_project` returns the same one again after 3 days. Persona/quirk/project are in every tick.
- A repeated successful action (rake, feed) succeeds every time: no habituation in the world.
- To check on device: recap quoting own last line and the fixed action order may anchor a 2B model.

Order of work (principle: change the model's input and let code decide; "don't repeat" is weak on 2B):
- [ ] L1 Per-resident loop score (zone + action_type + topic tokens of thought/say/action); add to `eval_emergence.py`; record a baseline
- [ ] L2 Cut self-reinforcement: no `last_thought` in the query while looping, cooldown for just-used memories, dedupe reflections
- [ ] L3 Graded intervention: hide looped topic from context -> withdraw looped action -> code forces a move / targeted micro-event
- [ ] L4 World habituation (repeat gives a different result) and simple needs that change the offered actions
- [ ] L5 Several projects per resident; show quirk only sometimes; shuffle action order
- [ ] L6 Optional: best-of-N for looping residents only; sampling tweaks (verify `mlx-vlm` batch support first)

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
