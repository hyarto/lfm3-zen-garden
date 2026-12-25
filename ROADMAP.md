# 🌸 Zen Garden — Ideas & Evolution Roadmap

This document captures the design ideas, experiments, and engineering upgrades we are most excited to explore next. The MVP proves that **`LFM3-VL-2B-MLX-6bit`** can run a 6-resident multimodal world in real time on a fanless M4 (~240 tok/s batched, <2 GB RAM). Now the fun part begins: turning a charming prototype into an unforgettable, endlessly watchable digital terrarium.

> **Status:** most items have a first implementation — see [todo.md](./todo.md) for what is done,
> what still needs real-device verification, and what is open.

Feel free to pick any track, remix ideas, or propose wilder ones!

---

## Track 1: Visual Craft, Atmosphere & Interactive UI 🎨

Right now `static/index.html` is a clean single-file prototype canvas. There is huge room to elevate it into an art piece you genuinely want left open on a second monitor:

1. **Richer Garden Art & Micro-Animations**
   - Upgrade procedural canvas zones into layered **ukiyo-e / sumi-e ink-wash or cozy isometric pixel art** (PixiJS / Three.js 2D / custom layered SVG+Canvas):
     - Actual dynamic **sand-raking trail animation** when Shizhou rakes a spiral vs concentric waves, and visible raindrop splashes dissolving the lines.
     - **Pathfinding along stepping stones** instead of straight-line gliding between zones, with subtle walking bob, sitting postures on cushions, and tiny held-item icons (e.g., someone visibly carrying the Wooden Tea Ladle or an umbrella when it rains!).
     - **Mochi the Calico Cat** with her own tiny animations (curled sleeping, tail flicking, chasing koi shadows by the bridge).
   - **Live Sun/Moon Arc & Seasonal Palette**: Real-time soft shadows, autumn falling maple leaves, spring sakura petals, winter snow drifting on eaves, and warm paper-lantern glow cones at dusk/night.
2. **Real-Time Streaming Push (WebSocket / SSE)**
   - Replace 3-second HTTP polling with **Server-Sent Events (SSE) or WebSockets** so resident movement, speech bubbles, and live thoughts appear instantaneously the moment each tick finishes.
3. **Interactive World Views**
   - **Relationship Force-Graph** (D3 / lightweight canvas): Visualize evolving friendships, mild rivalries (Shizhou vs Fengling over sand footprints!), and gossip clusters.
   - **Time-Travel Scrubber**: Replay any past day or tick from `garden.sqlite3`, or filter the garden by "dramatic moments" / "vision discoveries".
   - **Direct Gardener Chat / Whisper**: Click any resident to whisper a direct question or leave a gift directly in their hand, not just on the ground.
   - **Mobile-Friendly & Screensaver ("Ambient Bonsai") Mode**: One-click full-bleed canvas mode hiding all controls except floating whispers and subtle weather sound.

---

## Track 2: Deeper Agent Framework & Long-Horizon Emergence 🧠

Small 2B models shine brightest when supported by **smart cognitive scaffolding** rather than giant raw prompts. Key upgrades to prevent repetitive loops over multi-week runs:

1. **Two-Turn Social Dialogue & Interruptions**
   - Currently all 6 residents generate simultaneously in one `B=6` pass per tick, which means two people in the same zone can talk slightly past each other.
   - **Idea**: Add a fast **Conversation Micro-Loop** — when Resident A speaks directly to Resident B in the same zone, immediately trigger a snappy 1–2 turn back-and-forth exchange before the next world tick, creating genuinely witty dialogues and banter!
2. **True Episodic Memory Retrieval (Lightweight Vector / BM25 + Salience)**
   - Right now residents only see their 3 most recent reflections.
   - **Idea**: Add lightweight hybrid retrieval (SQLite FTS5 BM25 + tiny local embedding or keyword/entity tags) scored by `recency + salience + relevance` (Stanford Generative Agents style), plus **gossip propagation** (Resident A tells Resident B something they heard from Resident C, with slight telephone-game distortion!).
3. **Personal Goals, Micro-Quests & Emergent Traditions**
   - Give each resident a **rolling 1-day or 3-day personal project** (e.g., *Chamian trying to invent the perfect autumn tea*; *Shuyu trying to prove the 9th koi exists*; *Moqian compiling a "Book of Garden Complaints"*).
   - Allow residents to **invent new items or rituals** (e.g., "Lantern Lighting Hour at 19:00", "Tea Tasting Contest") that persist in SQLite and influence future schedules.
4. **Adaptive Thinking Mode (`enable_thinking=True` on Special Moments)**
   - `LFM3-VL-2B` natively supports a **thinking mode**!
   - Keep `enable_thinking=False` for ultra-fast routine ticks (~240 tok/s), and selectively flip `enable_thinking=True` for high-salience moments:
     - First time seeing an unusual Gardener photo (Vision + Thinking!)
     - Midnight Dream Reflection & Chronicle writing
     - Resolving a social conflict or mystery in the garden
5. **Anti-Repetition & Diversity Guardrails**
   - Track recent n-gram / phrase overlap across ticks; dynamically inject subtle environmental micro-events ("a frog leaps onto a lily pad", "a distant train whistle echoes", "the tea kettle lid rattles loose", "a stray gust knocks a poem off the noticeboard") whenever conversation entropy drops.
6. **Resident Studio (Create / Edit / Invite Guests)**
   - UI & API to spawn custom residents (or temporary "traveling visitors" who stay for 2 simulated days and leave behind a souvenir + legend!).

---

## Track 3: Unlocking LFM3-VL-2B Vision in Creative Ways 👁️

We specifically chose **`LFM3-VL-2B`** (a native vision-language model) instead of a text-only LLM. Let's make Vision a first-class superpower:

1. **Self-Aware Garden Snapshot ("Looking Around")**
   - Periodically render a clean visual snapshot of the garden canvas (or a photo-style illustration of the current zone/weather) and feed it to residents so they visually perceive crowding, rain puddles, or changes in the scenery.
2. **Visual Postcard Gallery & Art Critique Club**
   - Expand the `.16` Feed Postcard drop / local photo upload into an **Outdoor Gallery Easel** zone:
     - Residents gather around a newly pinned photo, inspect it via `LFM3-VL-2B`, debate what's in the image, invent wild backstories for it, and vote on whether to archive it in the Old Book Cabin!
   - Support **multi-frame / short video clip drops** (leveraging `LFM3-VL-2B`'s native video understanding!).
3. **Real-World Window (Optional Webcam / Desk / Street Cam Feed)**
   - Feed a periodic still frame from a desk cam, window cam, or real local weather sky cam into the garden's "Sky Mirror" zone — so the 2B residents literally watch real clouds, sunsets, or your desk lamp turn on and off in real time!

---

## Track 4: Ambient Audio, Multi-Voice TTS & "Zen Radio" Mode 🔊

1. **Procedural Web Audio Soundscape**
   - Zero-asset Web Audio API ambient layer synchronized with garden state: soft rain patter on wooden eaves, distant bamboo wind chime clinks when `chime == "chiming"`, gentle water ripples, and an actual resonant bronze bell chime when the Gardener clicks `🔔`.
2. **Ambient Voice Whisper Mode (Box `.15` TTS Integration)**
   - Toggleable **"Radio / Companion Mode"** in the UI: automatically narrate the Midnight Daily Chronicle or occasional standout spoken lines via `.15` TTS (`emotion` mapped dynamically from resident mood: `warm`, `playful`, `dry`, `somber`, `tender`).
   - Support **distinct per-resident emotion cues / voice presets** as more voices become available.
3. **Hands-Free Gardener Voice Commands (Future RK3576 ASR Bridge)**
   - Expose a clean natural-language Gardener endpoint (`POST /api/gardener/command`) so an external low-power ASR node (like an RK3576 running Whisper/SenseVoice) can speak commands like *"Make it rain and tell Chamian I left a mysterious letter at the bridge"*.

---

## Track 5: Engineering, Performance & Multi-Model Playground ⚙️

1. **Prefix Caching & KV Reuse (`mlx-vlm` APC)**
   - `mlx-vlm` 0.8+ exposes `apc` / `PromptCacheState`. Caching each resident's static persona/world header could cut prefill latency in half during high-speed Time-Lapse runs.
2. **Pluggable Model Backend & A/B Arena**
   - Abstract `model_runner.py` so residents can optionally run on different backends (e.g., `LFM3-VL-2B-MLX-6bit` vs `Qwen3-VL-2B` vs an OpenAI-compatible remote model for the Midnight Chronicler) — fun for comparing personality & emergent creativity across tiny models!
3. **macOS `launchd` Auto-Start + Backup & Export**
   - Add a `launchd` `.plist` template so the garden auto-starts cleanly on MacBook reboot, plus one-click export of a day's Chronicle & resident diaries as clean Markdown / HTML zine.
4. **Automated Simulation Evaluation Harness**
   - A CLI script (`eval_emergence.py`) that fast-forwards 100 ticks headlessly and reports quantitative health metrics: vocabulary diversity, silence ratio, zone mobility entropy, social interaction density, action validity rate, and memory recall rate — making prompt/agent tuning scientific instead of guesswork.

