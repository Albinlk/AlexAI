# System Architecture Specification

## 1. High-Level Architecture

The system is architected as a lightweight, zero-build, dual-engine local assistant consisting of two primary domains:
1. **The Knowledge Galaxy & Butler Brain** (Part One)
2. **The 3D Workshop & Synthesis Stage** (Part Two)

```mermaid
flowchart TD
    subgraph Browser ["Browser Client (Google Chrome)"]
        UI[Main Window: viewer/index.html]
        VoiceIn[webkitSpeechRecognition Engine]
        VoiceOut[Web Speech Synthesis API]
        ForceGraph[3d-force-graph Galaxy]
        HUD[Bottom Input & Status Bar]
        
        subgraph StageSandbox ["Sealed Iframe: viewer/stage.html"]
            direction TB
            Stage[Three.js 0.186.0 Engine]
            WKit[Workshop W API Kit]
            GuardPass[Shader Guard Pass]
            PostProc[AO + Bloom + Output Pass]
            Parts[Compiled Part Meshes]
        end
    end

    subgraph Backend ["Local Server (server.py: 4700)"]
        HTTP[HTTP Server @ 127.0.0.1:4700]
        Router[Voice & Request Router]
        Indexer[Note Scorer & Live Indexer]
        Parser[Fable Stream Parser & Queue]
        Config[(config.json - Root Only)]
        NotesStore[(Markdown Notes Directory)]
    end

    subgraph ExternalAPIs ["External AI Services"]
        Opus[Anthropic Claude Opus 5.5\nThe Brain / Butler]
        Fable[Anthropic Claude Fable 5.2\nThe Builder / Architect]
        OpenAI[OpenAI Image Edits API\nMiniature & Product Photo]
    end

    VoiceIn -->|Audio stream| UI
    UI -->|postMessage| Stage
    Stage -->|postMessage status/errors| UI
    UI -->|REST /chat, /remember, /build| HTTP
    HTTP --> Router
    Router --> Indexer
    Indexer <--> NotesStore
    Router -->|Messages API| Opus
    Router -->|Streaming Messages API| Fable
    Router -->|Images Edits Multipart| OpenAI
    Config -.->|Loaded on Startup| Router
    VoiceOut <---|Audio text| UI
```

---

## 2. Component Breakdown

### 2.1 The Knowledge Indexer (`build.py`)
- **Technology**: Pure Python 3 standard library only (`os`, `re`, `json`, `sys`, `pathlib`). No external packages.
- **Function**: Scans all `.md` files in the user notes directory.
- **Output**: Generates `viewer/graph-data.js` containing:
  ```javascript
  const GRAPH = {
    nodes: [
      { id: 0, label: "Title", group: "folder_name", excerpt: "..." }
    ],
    links: [
      { source: 0, target: 1 }
    ]
  };
  ```
- **Rule**: Every node index in the `nodes` array equals its numeric `id`. Later prompts strictly look up nodes by index.
- **Link Logic**: Bi-directional links formed if note content explicitly mentions another note's exact title or contains `[[wikilinks]]`.

### 2.2 The Local Server (`server.py`)
- **Host**: Strictly bound to `127.0.0.1` on port `4700`.
- **Static Root**: Serves **ONLY** the `viewer/` directory.
- **Security Constraint**: `config.json` is stored strictly in the project root, outside `viewer/`. The HTTP server must explicitly reject any path traversal or direct request attempting to retrieve `config.json`.
- **Core Endpoints**:
  - `POST /chat`: Scores notes via keyword overlap, calls Claude Opus 5.5, returns `{answer, nodes}`.
  - `POST /remember`: Appends a new markdown capture note, updates memory index, returns `{status, index}`.
  - `POST /build`: Initiates a new 3D model build with Claude Fable 5.2.
  - `GET /build/{id}/poll?after={n}`: Returns newly assembled parts as they stream from Fable 5.2.
  - `POST /build/{id}/say`: Fast intent classifier for user speech while a 3D build is open (`change`, `talk`, `new`, `other`).
  - `POST /build/{id}/render`: Calls OpenAI Images Edits API with beauty pass render and optional source image.
  - `POST /build/{id}/export-stl`: Generates binary STL files into the user's `Downloads/` directory.

### 2.3 The Main Galaxy Interface (`viewer/index.html`)
- **Technology**: Single-page HTML/CSS/Vanilla JS. Zero build step, no npm.
- **3D Engine**: `3d-force-graph` loaded from an exact pinned CDN.
- **Visuals**: Pitch black space, starfield background, glowing group-colored nodes, continuous slow idle rotation.
- **Interaction**:
  - Clicking a node flies the camera, illuminates direct neighbors, and opens a sliding side excerpt drawer.
  - Chat input bar docked at the bottom with real-time speech indicators.

### 2.4 The Sandboxed 3D Workshop Stage (`viewer/stage.html`)
- **Isolation**: Loaded into `viewer/index.html` via an `<iframe>` configured strictly with:
  ```html
  <iframe id="stage-frame" src="stage.html" sandbox="allow-scripts"></iframe>
  ```
- **Content Security Policy (CSP)**:
  ```http
  Content-Security-Policy: default-src 'none'; script-src 'unsafe-inline' 'unsafe-eval' https://unpkg.com https://cdnjs.cloudflare.com; style-src 'unsafe-inline'; img-src data: blob:; connect-src 'none';
  ```
  *(Untrusted model code runs in this frame; with `connect-src 'none'` and no `allow-same-origin`, it has zero network access and cannot access cookies, local storage, or `config.json`)*.
- **Communication**: Strict parent-child `window.postMessage` protocol.
- **Rendering Pipeline**:
  1. Base 3D Render (`Three.js 0.186.0`)
  2. Guard Pass Shader (replaces `NaN`/`Infinity` with zero, caps luminance spikes to prevent Bloom blackout)
  3. Ambient Occlusion (GTAO / SSAO)
  4. UnrealBloomPass (soft bloom for metals and glass)
  5. OutputPass (Tone mapping: Neutral, sRGB encoding)

---

## 3. Communication & Execution Lifecycle

### 3.1 Streaming Part Pipeline (Prompt 08)
```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Browser as Main Page (index.html)
    participant Server as server.py (Port 4700)
    participant Fable as Claude Fable 5.2
    participant Stage as Stage Iframe (stage.html)

    User->>Browser: "Jarvis, build me a mechanical watch movement"
    Browser->>Server: POST /build {prompt: "mechanical watch movement"}
    Server->>Fable: Stream Anthropic Messages API (max_tokens: 48000, effort: low)
    Server-->>Browser: Return {build_id: "xyz123", status: "started"}
    Browser->>Browser: Open Stage overlay, show checklist HUD
    
    loop Polling Stream /build/xyz123/poll?after=N
        Browser->>Server: GET /build/xyz123/poll?after=N
        Fable-->>Server: Stream chunks (//@part rotor | Balancing rotor ...)
        Server->>Server: Detect //@end delimiter -> finalize part JS
        Server-->>Browser: Return new completed parts [part_0, part_1]
        Browser->>Stage: postMessage({type: 'RUN_PART', name: 'rotor', code: '...'})
        Stage->>Stage: Execute async function(THREE, W), add to scene
        Stage-->>Browser: postMessage({type: 'PART_SUCCESS', name: 'rotor'})
        Browser->>Browser: Tick off checklist item on HUD
    end

    Fable-->>Server: Stream finishes with //@say "Movement complete, sir."
    Server-->>Browser: Return final status + say text
    Browser->>Browser: Web Speech API speaks completion line
```

---

## 4. Nine Critical Architectural Lessons Learned

Design lessons that shaped the implementation (several adapted from the third-party prompt pack credited in the README):

1. **Subject Matter Discipline**: The engine draws precision mechanical assemblies, cameras, drones, turntables, and architectural geometry with stunning realism. Organic shapes (humans, fabric, animals) degrade into toy-like meshes. Restrict automatic builds to precision physical items.
2. **The Guard Pass Shader**: In Three.js, unnormalized face normals or zero-length vectors in procedural code create `NaN` pixel values. When passed into UnrealBloomPass, one single `NaN` pixel corrupts the entire bloom buffer, turning the entire screen solid black with zero console errors. The custom Guard Pass shader immediately clamps `NaN` to `vec4(0.0)`.
3. **Never Rebuild on Change**: When the user requests an adjustment ("make the rotor gold"), the system must **never** discard the scene. The Fable classifier routes to incremental delta generation, overwriting only the specific named component mesh (`rotor`).
4. **Adaptive Camera & Sinking Floor in Exploded View**: Exploding a watch moves parts in 3D space. Thin vertical stacks require a high downward camera pitch; flat spread assemblies require a low side angle. Furthermore, components with negative Z/Y travel sink the reflective floor automatically so no part penetrates the floor plane.
5. **Real Surface Dot Snapping**: Label callout dots must not project from bounding box centers (which for rings or hollow cylinders sits in empty air). Vertices on the actual mesh surface are dynamically sampled (up to 100 candidate points), selecting the non-occluded surface point closest to the HUD label.
6. **Separating Reflections from Light**: Do not use emissive hazed textures for metallic glints. Softbox reflections must be driven by high-quality PMREM cube maps, keeping bloom thresholds high enough that specular highlights do not bleed across dark scenes.
7. **Draft in Live 3D, Finish with Diffusion**: Live 3D provides real-time rotational inspection and teardowns. Photorealism is achieved by handing off a clean camera snapshot to an image diffusion model (`gpt-image-2.6-sunburst`) with tilt-shift or macro parameters.
8. **Explicit Engraving Injection**: Image diffusion models hallucinate text unless explicitly constrained. Any text added to meshes via `W.text()` is extracted server-side and forcefully inserted into the image synthesis prompt: `The lettering on the object reads exactly: "..."`.
9. **Never Interrupt the User's Hands**: If the user is actively rotating or panning the 3D model with their mouse/touch when a finished photograph or miniature returns from the background worker, do not suddenly fade the image over the canvas. Park the image in a ready drawer and inform the user by voice.
