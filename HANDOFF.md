# Jarvis + Workshop Handoff

> **Last updated:** 2026-11-16
> **Model provider:** any OpenAI-compatible endpoint; developed against FreeLLMAPI at `http://127.0.0.1:3001/v1`

## Verified on 2026-11-16 (Windows 11, Python 3.12)

| Check | Command | Result |
|---|---|---|
| Unit and HTTP handler tests | `python -m unittest discover -s tests -p "test_*.py"` | 21 pass |
| Streamed chat in headless Chrome | one question, `gemini-3.5-flash-lite` | First text after 0.9 s, complete after 1.4 s. Same question with the old settings (`auto`, not streamed): 17.4 s. One sample each |
| Page load without internet libraries | headless Chrome, network log | 8 requests, none external; load event at 0.4 s |
| Offline drill | `python drill.py` | 5 pass |
| Live preflight (2026-11-27, server on 4701 via `PREFLIGHT_URL`) | `python preflight.py` | 11 pass, 0 fail |
| Live build (2026-11-27) | `python tests/live_workshop_check.py` | 4 parts, passed |
| Image to 3D analysis (2026-11-27) | `POST /upload-bench` with a synthetic PNG | Vision description returned, `can_build` true |
| Photo and miniature (2026-11-27) | `POST /build/{id}/photo`, `/miniature` | Provider returned 404 on `/images/edits`; server answers 502 cleanly. Needs another provider |
| Live build through FreeLLMAPI | `python tests/live_workshop_check.py` | 4 parts, completed |
| Page scripts parse | `node --check` on both module scripts | OK |
| Stage in headless Chrome 157, hand-written house | restore a saved build, screenshot | 3 parts, framed, labels spread |
| Stage in headless Chrome 157, model-built house | real build, then restore | Floor plan, exterior door, windows, furniture, hip roof |
| Endless loop in a part | saved build with `while (i > 0) { i = 1; }` | Stopped after 3 s, model rewrote the part, 6 parts on stage |
| STL export | click "3D Print It" in headless Chrome | One file, millimetres, Z up (house: 9600 x 6600 x 4000) |

Set `PREFLIGHT_URL` to run `preflight.py` against a server on another port. The 2026-11-27 loop-guard and
shared-wall changes were checked with node and unit tests only, not in a browser. The browser checks used a one-off script driving Chrome over its debugging
port; that script is not in the repository.

## Component status

| Component | File | Status |
|---|---|---|
| Notes indexer | `build.py` | Works |
| Server | `server.py` | Works; loopback by default, token required off loopback |
| Chat over notes | `server.py` | Works; full-note keyword search, per-tab history, real error on model failure. Streams when the request has `"stream": true` (one JSON object per line); 4 notes of 1500 characters, 800 tokens, 20 s timeout |
| Libraries | `viewer/vendor/` | Three.js and 3d-force-graph served locally, without sign-in, with `Access-Control-Allow-Origin: *` because the sandboxed stage has no origin |
| Memory capture | `server.py` | Works; never overwrites a note |
| Streamed part builds | `server.py` | Works; parts are parsed as the model writes them. A change request carries the current code of every part |
| Repair pass | `server.py`, `viewer/index.html` | A part the lint refuses, or that throws on the stage, goes back to the model once with its error (`POST /build/{id}/repair`) |
| Loop guard | `viewer/stage.html` | Every braced loop in generated code checks a deadline (3 s per part, 1 s per frame) |
| Camera | `viewer/stage.html` | Frames the whole model after each part, until the user drags |
| Receipts | `server.py` | One line per model call with duration and wait before the first chunk; token counts only when the provider reports them, no cost in dollars |
| Galaxy, voice, camera | `viewer/index.html`, `viewer/js/` | Works (voice and camera code not reviewed in the 2026-11-16 pass) |
| Render passes | `viewer/stage.html` | Render, guard, ambient occlusion (GTAO), bloom, output. A build started from a picture shows as additive hologram with a scan line, then fades to real materials when it completes |
| Stage, explode | `viewer/stage.html` | Works; labels point at the middle of each part |
| STL export | `viewer/stage.html`, `viewer/index.html` | One merged file in millimetres, Z up, saved by the host page (the sandbox cannot download). Parts overlap, so the mesh is not one watertight solid |
| `W.roundedBox`, `W.gear`, `W.tube` | `viewer/stage.html` | Geometry helpers |
| `W.text` | `viewer/stage.html` | Real lettering on a canvas texture (flat, not extruded geometry) |
| `W.floorplan` | `viewer/stage.html` | Rooms, interior and exterior doors, windows, `at` offsets, open-plan pairs, floor labels. Shared walls are drawn once |
| `W.furniture` | `viewer/stage.html` | One true-scale box per kind, with position and rotation |
| `W.roof` | `viewer/stage.html` | Flat, hip, gable. See-through at rest; "put the roof on" / "take the roof off" switch it |
| Pull apart | `viewer/stage.html` | Camera picks an angle from how pieces travel, returns on "put it together"; labels in two columns with leader lines ending in a dot on a real vertex; floor sinks and lightens. Typed or spoken "pull it apart" needs no model call |
| Architect prompt | `server.py` | `ARCHITECT_SYSTEM_PROMPT` used for plans and houses (`builder_prompt`) |
| Photo and miniature | `server.py` | Needs a provider with `/images/edits`; not exercised here |

## Known gaps

- `docs/` describes the target design. The pack is otherwise implemented; see Known gaps. "How much did that cost" answers
  with calls, tokens and seconds from the receipts, never dollars.
- A frozen stage cannot be reloaded: Chrome puts the new frame in the same stuck process. The loop guard now also wraps simple unbraced loops (`for (;;) x();`); a loop whose body contains quotes, braces or an `else`, and a `while` right after `}`, stay unguarded. If the stage goes silent for 10 seconds the page says so and asks for a reload.
- Bloom overexposes the tops of floor-plan walls.
- A restored build replays every stored version of a part, including one that failed before its repair.
- The `auto` chat model sometimes returns its reasoning instead of an answer, and took 17 s where a fixed
  fast model took 1.4 s. The examples now name `gemini-3.5-flash-lite`; `auto` stays as the fallback.
- Sentence-by-sentence speech was not heard: the browser check ran muted. Frame rate was not compared
  before and after the rendering changes.
- `prompts/` and the prompt-pack PDF are third-party material. They are kept out of git; check the licence
  before publishing them.

## Runbook

```
python build.py        # re-index notes
python server.py       # http://127.0.0.1:4700/index.html  (add ?mute=1 for a silent tab)
```

Configuration is in `README.md`.
