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
- [ ] E1 Eval harness `eval_emergence.py` (R5.4)
- [x] E2 Anti-repetition guard + environmental micro-events (R2.5)
- [x] E3 Episodic memory retrieval: recency + salience + relevance (R2.2)
- [x] E4 Gossip propagation (R2.2)
- [ ] E5 Conversation micro-loop (R2.1)
- [ ] E6 Adaptive thinking on special moments (R2.4)
- [x] E7 Personal projects + rituals (R2.3)
- [ ] E8 Resident studio: custom residents & travelling visitors (R2.6)

## P1 — Platform / API (Track 5, 1, 4)
- [ ] A1 SSE push `GET /api/stream` with polling fallback (R1.2)
- [ ] A2 Whisper / gift to one resident (R1.3)
- [ ] A3 Natural-language `POST /api/gardener/command` (R4.3)
- [ ] A4 Markdown / HTML zine export (R5.3)
- [ ] A5 launchd plist + portable `start_garden.sh` (R5.3)
- [ ] A6 History API for time travel (R1.3)

## P2 — Frontend (Track 1, 4)
- [ ] U1 SSE client
- [ ] U2 Web Audio soundscape + bell (R4.1)
- [ ] U3 Radio mode: auto-narrate via TTS, mood → emotion (R4.2)
- [ ] U4 Ambient screensaver mode + mobile layout (R1.3)
- [ ] U5 Relationship graph (R1.3)
- [ ] U6 Time-travel scrubber (R1.3)
- [ ] U7 Seasons, sun/moon arc, lantern glow (R1.1)
- [ ] U8 Sand raking trail, stepping-stone paths, held items, cat animations (R1.1)
- [ ] U9 Whisper / studio / export controls

## P2 — Vision (Track 3)
- [ ] V1 Gallery easel: gather, critique, vote to archive (R3.2)
- [ ] V2 Garden snapshot "looking around" (R3.1)
- [ ] V3 Sky mirror from optional webcam URL (R3.3)

## Blocked / needs the M4
- [ ] [M4] Video clip drops (R3.2) — confirm `mlx-vlm` video API for LFM3-VL
- [ ] [M4] Prefix caching / APC (R5.1) — needs real timing on device

## Session log
- S1: cloned, read docs, created this board. Dev box is Linux x86 (no MLX) → verify with mock backend.
