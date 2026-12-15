# API & Network Protocol Specification

## 1. Network Topology & Conventions

- **Server Bind Address**: `127.0.0.1:4700` (Strictly localhost only; reject non-loopback binds).
- **Format**: All JSON endpoints consume and return UTF-8 encoded JSON with `Content-Type: application/json`.
- **Static Root**: `viewer/`. The server strictly refuses any request to root paths or parent directories containing `config.json` or source scripts.

---

## 2. Configuration (`config.json`)

Stored in the root directory (never in `viewer/`):

```json
{
  "anthropic_api_key": "PUT-YOUR-KEY-HERE",
  "model": "claude-opus-5-5",
  "fable_model": "claude-fable-5-2",
  "openai_api_key": "PUT-YOUR-KEY-HERE",
  "image_model": "gpt-image-2.6-sunburst"
}
```

---

## 3. Knowledge & Butler Endpoints (Part One)

### 3.1 `POST /chat`
Submits a query to the Butler Brain. Notes are scored against the query by keyword overlap (title matches weighted 3x). The top 6 notes are injected into Claude Opus 5.5.

#### Request
```json
{
  "message": "What is our Q3 pricing strategy?",
  "history": [
    { "role": "user", "content": "Hello" },
    { "role": "assistant", "content": "Good day, sir." }
  ]
}
```

#### Response (Success: 200 OK)
```json
{
  "answer": "We have standardized on a tiered subscription model, sir, reserving bespoke agreements strictly for enterprise engagements.",
  "nodes": [4, 12]
}
```

#### Opus 5.5 Parameters
- `thinking`: Always enabled. Never send `thinking: { "type": "disabled" }`.
- `output_config`: `effort: "medium"`.
- `max_tokens`: Minimum 2000 (covers combined thinking budget and visible prose).
- Fallback: If returned content is empty due to token budget depletion, retry once with `max_tokens: 4000`.

---

### 3.2 `POST /remember`
Invoked when user begins an utterance with `"remember that"`, `"note to self"`, or `"log this"`.

#### Request
```json
{
  "text": "the finish window should be 900 milliseconds"
}
```

#### Processing Pipeline
1. Extracts title from the first 4-6 words: `finish-window-900-milliseconds.md`.
2. Writes markdown file to `notes/captures/YYYY-MM-DD-title.md` with timestamp and raw text.
3. Appends node to running in-memory graph index and updates `viewer/graph-data.js`.
4. Calculates closest related node using cosine/keyword distance.

#### Response (200 OK)
```json
{
  "status": "stored",
  "filename": "captures/2026-11-15-finish-window.md",
  "node": {
    "id": 42,
    "label": "Finish Window 900 Milliseconds",
    "group": "captures",
    "excerpt": "the finish window should be 900 milliseconds..."
  },
  "parent_index": 3,
  "reply": "Noted and filed away into your archives, sir."
}
```

---

## 4. Workshop & Builder Endpoints (Part Two)

### 4.1 `POST /build`
Launches a 3D assembly task with the configured OpenAI-compatible builder model.

#### Request
```json
{
  "prompt": "mechanical watch movement",
  "source_image": null
}
```

Image builds first use `POST /upload-bench` with a base64 image data URL and
`allow_vision: true`. The flag records explicit consent to send the image to
the configured vision service. Its returned visual reconstruction prompt is
then passed to `POST /build`.

#### Response (200 OK)
```json
{
  "build_id": "bld_78129a0e",
  "title": "Mechanical Watch Movement",
  "status": "streaming"
}
```

#### Part Protocol
The server initiates an asynchronous background worker with a bounded model
request, parses the returned Part Stream Format, and makes completed parts
available through the polling endpoint. This avoids provider streams that send
heartbeats indefinitely while preserving incremental browser-side assembly.

The model outputs text according to the **Part Stream Format**:
```
//@title Mechanical Watch Movement
//@part base-plate | Machining the primary brass base plate
(function(THREE, W) {
  const geo = new THREE.CylinderGeometry(2, 2, 0.1, 64);
  const mat = W.metal('brass');
  const mesh = new THREE.Mesh(geo, mat);
  W.add(mesh, { explode: [0, -1.2, 0], label: "Main Plate" });
  W.frame([0, 0, 0], 3);
})
//@end
//@part balance-wheel | Assembling balance wheel and hairspring
...
//@end
//@say The movement is assembled and calibrated, sir.
```

---

### 4.2 `GET /build/{id}/poll?after={n}`
Long-polling or frequent polling endpoint queried by `viewer/index.html` 3 times per second.

#### Parameters
- `after`: Integer index of the last received part.

#### Response (200 OK)
```json
{
  "build_id": "bld_78129a0e",
  "title": "Mechanical Watch Movement",
  "status": "building", // "building" | "completed" | "failed"
  "parts": [
    {
      "index": 2,
      "name": "escapement",
      "status_text": "Installing ruby pallet fork and escape wheel",
      "code": "/* Three.js code */"
    }
  ],
  "say": null,
  "wait_line": "Securing the jewel bearings now, sir..."
}
```

---

### 4.3 `POST /build/{id}/say`
Handles voice queries or instructions spoken while a 3D build is displayed on screen.

#### Request
```json
{
  "message": "make the rotor rose gold"
}
```

#### Pipeline & Intent Classification
A small, fast Claude Fable 5.2 structured output call classifies the message into one of four actions:

```json
{
  "action": "change" | "talk" | "new" | "other",
  "immediate_reply": "Right away, sir."
}
```

#### Actions
1. **`change`**: 
   - Generates delta parts. Only modified or newly added components are streamed back under their existing part names.
   - Stage updates parts in-place; camera and unaffected parts remain stationary.
2. **`talk`**:
   - Model answers conversational questions directly from the parts inspection context without triggering 3D updates.
3. **`new`**:
   - Closes current build, archives artifacts, and triggers a clean build.
4. **`other`**:
   - Dispatches prompt to the general Butler knowledge brain (`POST /chat`).

---

### 4.4 `POST /build/{id}/photo` & `POST /build/{id}/miniature`
Submits stage snapshots to OpenAI image synthesis.

#### Request (JSON)
- `stage_image`: PNG data URL from `W.beauty()`
- `lettering`: Array of strings collected from active `W.text()` instances
- `allow_external_generation`: Must be `true`, set only after browser consent

#### Response (200 OK)
```json
{
  "status": "ok",
  "mode": "photo",
  "image_data": "data:image/png;base64,..."
}
```

The generated image is returned directly to the authenticated browser and is
not exposed through an unauthenticated artifact URL.

---

### 4.5 `POST /build/{id}/export-stl`
Accepts binary STL geometry from the stage, writes individual files for all registered components into `~/Downloads/<build-title>/`, and returns file paths.
