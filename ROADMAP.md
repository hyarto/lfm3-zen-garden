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


---

## Track 6: Wave 2 — Self-Referential Art, Mysteries, Living Ecology & Cluster Pulse ✨

> **Status:** items 1–5 are implemented and tested off-device; LAN services and the M4 are unverified (see todo.md).

Wave 1 built a rock-solid engine (43 passing tests, painterly canvas, SSE, audio, and anti-loop psychology that cut looping from 25.1% → 6.1%). Wave 2 turns the garden into a living, self-referential, homelab-connected story world:

1. **Self-Referential Illustrated Chronicle Loop (.16:18080 Qwen-Image → LFM3-VL Critique)** 🎨
   - After Midnight Chronicle generation (or manual POST /api/chronicle/now), optionally call local LAN Qwen-Image-2.1 proxy (QWEN_IMG_URL, default http://192.168.124.16:18080/v1/images/generations) with a distilled ink-wash / ukiyo-e illustration prompt derived from the day's headline, summary, and poem (non-blocking background thread, fail-gracefully if .16 is busy/offline).
   - Save the resulting PNG into data/drops/chronicle_day{N}.png, attach image_path to the chronicles table (idempotent migration!), display it inside the Daily Chronicle card and Zine export, AND pin it to the **Gallery Easel** the next morning so residents inspect their own illustrated history using **LFM3-VL-2B Vision** and critique how they were drawn!
   - Contract for .16:18080: POST /v1/images/generations with {"prompt": "...", "size": "768x768", "response_format": "b64_json"} → returns {"data": [{"b64_json": "..."}]} (~26s wall time; use 	imeout=90 in a background worker thread so simulation ticks never stall).

2. **Multi-Day Emergent Mysteries (3-Clue Story Arcs)** 🕵️
   - Every 2–3 simulated days (or triggered via a Gardener "Start Mystery" button), quietly seed a lightweight 3-clue mystery across different zones (e.g., *The Missing Tea Ladle*, *Who Rang the Midnight Bell?*, *Half a Map Mochi Carried Home*, *The Scale of the Ninth Koi*).
   - Drop physical clue items + cryptic noticeboard fragments without scripting outcomes — let residents discover clues, gossip, pin theories, and resolve (or hilariously mis-solve!) the mystery into a lasting Garden Legend saved in memories and chronicles.

3. **Simple Item Crafting & Living Garden Ecology** 🌱
   - **Crafting**: Residents carrying or standing near compatible items can craft persistent garden artifacts (e.g., allen pine needles + warm water → *Pine-Needle Specialty Tea*; rass scrap + bamboo twig → *New Wind Chime*; 3 old noticeboard slips → Moqian binds a *Book of Garden Rumors* placed in the Old Book Cabin that actually summarizes real past notices when read!).
   - **Ecology**: Multi-tick weather persistence visibly grows the garden — consecutive rain grows fresh moss on sand-court boulders and blooms lotus buds in the koi pond; autumn breeze piles swept leaves on the bamboo path; residents notice and react to ecological milestones.

4. **Homelab Cluster Barometer (.16:18099/api/cluster → Garden Atmosphere)** 🌉
   - Optional toggle ("Cluster Sync Mode") polling CLUSTER_URL (default http://192.168.124.16:18099/api/cluster, every 60s, fail-gracefully) to turn real homelab telemetry into gentle poetic metaphors:
     - High node temps / heavy load → warm humid afternoon or distant rolling thunder;
     - .22 RTX 5060 active & producing new feed milestones (e.g. every +500 images) → automatic "Postman Delivery" dropping a fresh .16 postcard into the garden easel;
     - Quiet late-night cluster → crisp starry sky with extra fireflies.
   - Turns the Zen Garden into a serene ambient screensaver for the entire 7-node homelab.

5. **Real-Model Loop & Dialogue Polish (Closing Open Findings from 	odo.md)** 🔧
   - **L3 Graded Topic Intervention + Multi-Facet Personas**: Rotate persona facets instead of repeating the resident's obsession word every tick, and temporarily hide looped topic words from context when a resident's topic score spikes.
   - **ACTION: walk_to_<zone> Fallback**: When a 2B resident writes MOVE: stay but puts a valid destination zone in ACTION (e.g. walk_to_tea_pavilion), automatically execute the move in code.
   - **Dialogue Micro-Loop Polish**: Strip accidental echoed speaker prefixes (e.g. "Shuyu: The koi could be..." when replying to Shuyu) in ngine_social.py so speech bubbles stay natural.
   - **Richer Character Life in scene.js**: Add seated postures on veranda/pavilion cushions, gentle action animations (raking, pouring tea, fishing ripples), and soft directional shadows synced to the sun/moon arc.
   - **Thirst & Habituation Tuning**: Clearer pavilion state hints (	ea pot is cold, brew_tea first) and tuned world_rules.habituate threshold so futile turns feel playful without excessive refusal.
