# Jarvis + Workshop

[![CI](https://github.com/Albinlk/AlexAI/actions/workflows/test.yml/badge.svg)](https://github.com/Albinlk/AlexAI/actions/workflows/test.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A local voice assistant that answers from your Markdown notes, shown as a 3D knowledge galaxy, with a sandboxed
3D workshop that turns one sentence into a multi-part model.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

> **Sample data:** everything in `notes/` (companies, clients, people, contracts, prices, patents) is
> **fictional demo content** written to exercise the galaxy and search. Any resemblance to real people or
> businesses is coincidental; brand names of commercial tools appear only as generic examples.

## Features

- 3D force-directed "galaxy" of your Markdown notes with `[[wikilink]]` edges (`build.py`).
- Chat grounded in your notes; the camera flies to the source notes; streamed answers spoken aloud.
- Browser speech in both directions, plus voice memory capture (`remember that ...`).
- Drag-and-drop note upload; image upload or screen capture to rebuild a picture in 3D.
- Workshop: streamed, part-by-part 3D builds in a sandboxed Three.js iframe; edit parts by voice, pull apart,
  export STL, optional photo/miniature finishes via an image API.
- Python standard library only; works with any OpenAI-compatible endpoint (bring your own API key).
- Hardened by default: loopback only, token required off loopback, strict CSP sandbox for generated code.

## Overview

1. **Galaxy (Part One):** a 3D force-directed graph of the notes in `notes/`, a "Butler" persona that answers
   from those notes and flies the camera to the sources, browser speech in both directions, and voice memory
   capture (`remember that ...`).
2. **Workshop (Part Two):** a sandboxed Three.js stage. One sentence becomes a multi-part 3D model that
   streams in part by part. Parts can be replaced by voice, pulled apart, exported as STL, and sent to an image
   model for a product photo or a miniature.

The server is Python standard library only. It talks to any **OpenAI-compatible** chat endpoint; the default
setup is FreeLLMAPI (Docker image `ghcr.io/tashfeenahmed/freellmapi`) on `http://127.0.0.1:3001/v1`.

```
Browser (Chrome)
  viewer/index.html   galaxy, voice, chat, uploads
  viewer/stage.html   3D stage in <iframe sandbox="allow-scripts">, CSP connect-src 'none'
        |  HTTP, same origin only
server.py  (127.0.0.1:4700)
  /chat  /remember  /upload-note  /upload-bench  /build  /build/{id}/poll|say|repair|photo|miniature  /builds  /healthz
        |  OpenAI-compatible API
JARVIS_BASE_URL  (chat, vision, streamed part generation, /images/edits)
```

## Quick start

1. Python 3.10+ and Google Chrome (needed for `webkitSpeechRecognition`). No `pip install`, no npm.
   Three.js 0.186.0 and 3d-force-graph 1.73.3 are served from `viewer/vendor/` (both MIT, licences
   alongside), so the pages load without internet access.
2. Bring your own model endpoint and API key. Configure it either with environment variables (listed in
   `.env.example`; `server.py` reads the process environment and does not load `.env` itself, Docker Compose
   does) or with a `config.json` in the project root (never served, never committed):
   ```json
   {
     "base_url": "http://127.0.0.1:3001/v1",
     "api_key": "your-key",
     "model": "gemini-3.5-flash-lite",
     "fable_model": "gemini-3.5-flash-lite",
     "vision_model": "gemini-3.5-flash-lite"
   }
   ```
3. Index the notes and start the server:
   ```
   python build.py
   python server.py
   ```
4. Open <http://127.0.0.1:4700/index.html>.

The server listens on `127.0.0.1` only. To listen on another interface set `JARVIS_HOST` **and**
`JARVIS_ACCESS_TOKEN`; it refuses to start on a non-loopback address without a token. The browser then signs
in with username `jarvis` and the token as password.

## Configuration

| Variable | `config.json` key | Effect |
|---|---|---|
| `JARVIS_BASE_URL` | `base_url` | OpenAI-compatible endpoint |
| `JARVIS_API_KEY` | `api_key` | Key for that endpoint (required) |
| `JARVIS_MODEL` | `model` | Chat model. Name a fast model; `auto` may route to a slow reasoning model |
| `JARVIS_FABLE_MODEL` | `fable_model` | 3D part generator model |
| `JARVIS_VISION_MODEL` | `vision_model` | Image analysis model |
| `JARVIS_FALLBACK_MODELS` | `fallback_models` | Comma-separated models tried when the first fails |
| `JARVIS_IMAGE_BASE_URL`, `JARVIS_IMAGE_MODEL` | `image_base_url`, `image_model` | Endpoint and model for `/images/edits` |
| `JARVIS_ACCESS_TOKEN` | `access_token` | Enables HTTP Basic sign-in; required off loopback |
| `JARVIS_OPENAI_API_KEY` | `openai_api_key` | Key for the image endpoint (falls back to `JARVIS_API_KEY`) |
| `JARVIS_PROVIDER` | `provider` | Label used by `preflight.py` (e.g. `freellmapi`) |
| `JARVIS_HOST`, `PORT` | - | Listen address (default `127.0.0.1`) and port (default `4700`) |
| `PREFLIGHT_URL` | - | Server URL for `preflight.py` (default `http://127.0.0.1:4700`) |

Environment variables win over `config.json`.

## Using it

- Ask a question: Jarvis answers from the notes and the camera dives to the source nodes. The answer
  streams in and is spoken sentence by sentence.
- `remember that ...` writes a new note to `notes/captures/` and adds a node. Existing notes are never
  overwritten.
- `build me a ...` starts a build. Parts appear on the stage as the model writes them, at real size in
  metres; the camera frames the model by itself. A part that fails is sent back to the model once.
- `build me a two-bedroom house with furniture and a hip roof` uses the floor-plan kit.
- "3D Print It" saves one STL file in millimetres with Z up.
- While the stage is open, `make the shade gold` regenerates only the affected part; questions about the build
  are answered about the build; anything else is answered from the notes.
- Upload, paste, drag, or screen-capture an image to reconstruct it in 3D. The browser asks before sending
  pixels to the vision provider.
- Product photo and miniature need a provider that implements `/images/edits`, and also ask first.
- Every model call appends a line (model, duration, wait before the first streamed chunk, token counts
  when the provider reports them) to `builds/receipts.jsonl`.

## Tests

```
python -m unittest discover -s tests -p "test_*.py"   # offline unit and HTTP handler tests
python drill.py                                        # offline parser fuzz, sandbox seal, receipts
python preflight.py                                    # live, needs a running server and model endpoint
python tests/live_workshop_check.py                    # live, one real build
```

GitHub Actions runs the two offline commands on every push.

## Docker

1. Copy `.env.example` to `.env`; set `JARVIS_API_KEY` and `JARVIS_ACCESS_TOKEN`.
2. Make sure the model endpoint is reachable at `JARVIS_BASE_URL` (default: FreeLLMAPI on the Docker host).
3. `docker compose up --build -d`, then open <http://localhost:4700>.

Notes, builds, and the graph are mounted from the working folder, so they survive a rebuild.

### Render

`render.yaml` deploys the image as a free web service. Enter `JARVIS_API_KEY`, `JARVIS_BASE_URL`, and
`JARVIS_ACCESS_TOKEN` as secret environment variables. Free services spin down after 15 minutes idle and
their disk is ephemeral, so captures and builds do not survive a restart.

## Security model

- Generated part code runs only inside `viewer/stage.html`: an iframe with `sandbox="allow-scripts"` (no
  same-origin) served with `connect-src 'none'`. That is the security boundary. The server-side code check
  is a lint for model mistakes, not a defence.
- `config.json` is never served. POST endpoints refuse cross-origin requests and non-JSON bodies.
- Images leave the machine only after an explicit confirmation in the browser.

## Layout

| Path | Role |
|---|---|
| `server.py` | HTTP server, model calls, part-stream parser, build jobs |
| `build.py` | Scans `notes/`, writes `viewer/graph-data.js` |
| `viewer/` | Web root: galaxy (`index.html`), stage (`stage.html`), `js/`, `css/` |
| `notes/` | Markdown knowledge base; `captures/` is written by the server |
| `builds/` | Build jobs, bench images, receipts (git-ignored) |
| `tests/`, `drill.py`, `preflight.py` | Offline and live checks |
| `docs/` | Design specifications. They describe the target design; some parts are ahead of the code |

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [API and protocol](docs/API_SPEC.md)
- [3D stage and W kit](docs/STAGE_SPEC.md)
- [Voice pipeline](docs/VOICE_PIPELINE.md)
- [Prompt engineering](docs/PROMPT_ENGINEERING.md)
- [Security and sandbox](docs/SECURITY_SANDBOX.md)
- [Testing and preflight](docs/TESTING_AND_PREFLIGHT.md)
- [Implementation roadmap](docs/IMPLEMENTATION_ROADMAP.md)
- [Development flow](DEVELOPMENT_FLOW.md)

## Privacy and external services

- Note excerpts and your questions are sent to the model endpoint you configure. Use a local gateway if they
  must stay on your machine.
- Chrome's `webkitSpeechRecognition` sends microphone audio to Google for transcription.
- `notes/captures/` (voice memories, uploads) and `builds/` are git-ignored. `viewer/graph-data.js` is
  regenerated from `notes/` and will contain excerpts of your own notes once you add them.

## Contributing

Contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) and the [Code of Conduct](CODE_OF_CONDUCT.md).

## Security

Please report vulnerabilities privately through GitHub Security Advisories (**Security** tab, **Report a
vulnerability**), not in public issues. See [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE) © 2026 ALK.

Third-party components in `viewer/vendor/` (three.js, 3d-force-graph and its bundled dependencies) keep their
own licenses; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Acknowledgements

The feature set and build order were inspired by Zubair Trabzada's *Give Your Jarvis a Workshop* prompt pack.
The pack itself is third-party material and is not included in this repository; the code, prompts and
documentation here are this project's own.
