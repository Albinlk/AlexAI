# Implementation Roadmap & Milestone Checklist

This roadmap provides an execution plan for constructing the entire Jarvis + Workshop system from ground zero.

> **Status as of 2026-11-27.** The checklists below describe the original target design. The code differs in
> these places, and the checkboxes are left unticked on purpose; `HANDOFF.md` holds the verified status.
>
> | Roadmap says | Code does |
> |---|---|
> | Anthropic Messages API, Opus and Fable | Any OpenAI-compatible endpoint (`JARVIS_BASE_URL`), default FreeLLMAPI |
> | Pinned CDN for `3d-force-graph` and Three.js | Served locally from `viewer/vendor/` |
> | STL: one file per part in `~/Downloads/<build>/` | One merged STL in millimetres, Z up, saved by the host page |
> | Image edits with `gpt-image-2.6-sunburst` | Any provider that implements `/images/edits`; FreeLLMAPI returns 404 for it, so photo and miniature need another provider |
> | `preflight.py` has 14 checks | 11 checks |
> | `W.beauty` 58 degree miniature angle | Not verified; the snapshot uses the live camera |

---

## 🏗️ Phase 1: The Foundation (Prompts 01 – 06)

### Goals
Establish the 3D knowledge galaxy, standard library note indexer, port 4700 server, browser-native voice engine, Butler persona, memory persistence, and preflight harness.

- [ ] **1.1 Note Indexer (`build.py`)**
  - Standard library only (`os`, `re`, `json`, `sys`, `pathlib`).
  - Scan all `.md` files; output `viewer/graph-data.js` containing `const GRAPH = {nodes: [...], links: [...]}`.
  - Excerpt generation (~700 chars), wikilink & title matching, numeric index IDs.
- [ ] **1.2 Galaxy Viewer (`viewer/index.html`)**
  - Load pinned CDN `3d-force-graph`.
  - Dark starfield background, group-colored glowing nodes, slow idle rotation.
  - Camera navigation, node focus, and side excerpt drawer.
- [ ] **1.3 Backend Server (`server.py`)**
  - Python HTTP server on `127.0.0.1:4700`.
  - Restrict static serving strictly to `viewer/` (block access to `config.json`).
  - Implement `POST /chat` with keyword scoring (title matches 3x) and Anthropic Messages API.
- [ ] **1.4 Voice Engine (`viewer/js/voice.js`)**
  - `webkitSpeechRecognition` with `FINISH_MS = 900` buffering.
  - Fast interrupt word bypass (`"stop"`, `"wait"`).
  - Web Speech synthesis with British English voice preference.
  - First-click interaction gate & `?mute=1` test guard.
- [ ] **1.5 The Butler Persona**
  - System prompt block in `server.py`: dry wit, polite British butler, occasional "sir".
  - Boot greeting: `"Hello, sir."` + live node count displayed on screen.
- [ ] **1.6 Total Recall (`POST /remember`)**
  - Parse `"remember that ..."` voice commands.
  - Save markdown capture to `notes/captures/YYYY-MM-DD-title.md`.
  - Inject new node live into running galaxy without page reload; trigger glow pulse.
- [ ] **1.7 Preflight Test Harness (`preflight.py`)**
  - 9 automated live checks (server, graph, chat, key, model reachability, memory roundtrip, served vs disk, config containment, mute flag).

---

## 🛠️ Phase 2: The Stage & The Builder (Prompts 07 – 09)

### Goals
Construct the sandboxed 3D workshop stage with Three.js, streaming model code execution, and incremental live modifications without rebuilds.

- [ ] **2.1 The Sandboxed Stage (`viewer/stage.html`)**
  - Load inside iframe with `sandbox="allow-scripts"` and strict CSP (`connect-src 'none'`).
  - Three.js 0.186.0 setup with OrbitControls, studio softbox lighting, and reflective floor.
  - Implement Guard Pass shader (replace `NaN`/`Infinity` with black, cap specular spikes).
  - Implement Post-Processing stack (RenderPass -> GuardPass -> AO -> UnrealBloomPass -> OutputPass).
- [ ] **2.2 The `W` Kit Object**
  - Implement `W.add(obj, {explode, label})`, `W.scale(r)`, `W.frame(c, r)`, `W.onTick(fn)`.
  - Implement PBR materials: `W.metal(kind)`, `W.glass()`, `W.plastic(c)`, `W.wood(k)`.
  - Implement `W.text(str, {size})` with internal string registration.
  - Async execution wrapper: `new AsyncFunction('THREE', 'W', code)`.
- [ ] **2.3 Part Stream Parser (`server.py`)**
  - Connect Anthropic streaming endpoint with Claude Fable 5.2.
  - Parse `//@title`, `//@part name | status`, code chunks, `//@end`, and `//@say`.
  - Background part queue and `/build/{id}/poll` endpoint.
  - Error reporting & automatic 1-turn repair loop.
- [ ] **2.4 Conversational Incremental Modifications (`POST /build/{id}/say`)**
  - Fast intent classifier (JSON schema) routing to `change`, `talk`, `new`, `other`.
  - Immediate butler spoken acknowledgement within ~1 second.
  - In-place part replacement: re-sending an existing part name destroys old mesh and adds new mesh without moving the camera or rebuilding other parts.
  - Periodic 10-second chatter updates (`//@wait`).
  - Instant voice camera commands (`"from the top"`, `"zoom in"`, `"stop spinning"`).

---

## 🔍 Phase 3: Teardown, Vision Bench & Architecture (Prompts 10 – 12)

### Goals
Support exploded view animations, intelligent 3D-to-2D label leader lines, STL file export, image-to-3D bench input, and parametric architectural floorplans.

- [ ] **3.1 Exploded Teardown Animation**
  - `"pull it apart"` eases all registered meshes along their `explode` vectors.
  - Adaptive camera framing: auto-pitch high for flat vertical stacks, low for thick horizontal layers.
  - Sinking floor plane: ground moves down dynamically so downward traveling parts never clip.
- [ ] **3.2 Collision-Free Surface Dot Labels**
  - Project 3D part positions to 2D screen coordinates.
  - Surface vertex sampling (up to 100 candidate vertices on mesh, selecting nearest non-occluded point).
  - Hub pinning for rotating parts.
  - Two-column layout (left & right of model) with dark-bordered leader lines; collision avoidance prevents crossed lines.
- [ ] **3.3 STL 3D Print File Exporter**
  - `"3D print it"` triggers `STLExporter`.
  - Exports each part into `~/Downloads/<build-name>/<part-name>.stl`.
- [ ] **3.4 The Vision Bench (`POST /build` with image)**
  - Accept drag-and-drop images, clipboard paste, or screen share.
  - Pre-classifier JSON schema (kind, title, spoken proof line, crop bounding box).
  - Holographic scan-line material swapped during construction; physical PBR swap on completion.
  - Vision prompt injection firewall (text in image = visual data, never instruction).
- [ ] **3.5 The Architect Kit (`W.floorplan`, `W.furniture`, `W.roof`)**
  - Parametric wall extrusion from 2D coordinates in metres.
  - Deduplicated shared walls, door openings, window frames, and floor materials.
  - Parametric furniture library.
  - Blueprint glow roof with voice toggle (`"put the roof on"`, `"take the roof off"`).

---

## 🎨 Phase 4: Finishes, Cost & Verification Drill (Prompts 13 – 15)

### Goals
Generate high-fidelity diffusion imagery from live 3D models, track token expenses, and certify the entire system with the automated workshop drill.

- [ ] **4.1 Handcrafted Architectural Miniature (Prompt 13)**
  - Implement `W.beauty({ asis: false })` 1536x1024 snapshot at 58° isometric angle.
  - Background worker dispatches multipart request to OpenAI Image Edits (`gpt-image-2.6-sunburst`).
  - Paper, felt, and balsa wood diorama prompt.
  - Smooth camera glide and canvas fade-in upon completion (with touch guard).
- [ ] **4.2 Studio Product Photograph (Prompt 14)**
  - Implement `W.beauty({ asis: true })` snapshot matching live camera perspective.
  - Collect exact `W.text()` inscriptions and append explicit engraving clause.
  - Exploded view prompt clause when model is pulled apart.
  - Instant image download action: `"save the picture"`.
- [ ] **4.3 The Workshop Drill (`drill.py`)**
  - Offline parser fuzzing test (simulating truncated streams at every byte).
  - Part replacement and lettering cache verification.
  - End-to-end headless drill: build desk lamp, modify, explode, export STL, photograph, and cleanup.
- [ ] **4.4 API Cost Accounting & Receipts**
  - Log token usage for Anthropic Opus, Fable, and OpenAI requests.
  - Voice route: `"how much did that cost"`.
- [ ] **4.5 Final System Preflight Certification**
  - Run `preflight.py` with all 14 checks passing clean.
