# Developer Quickstart & Setup Guide

This guide walks you through setting up and running Jarvis and the Workshop locally.

---

## 🚀 1. Prerequisites

- **OS**: Windows, macOS, or Linux.
- **Python**: 3.10 or higher.
- **Browser**: Google Chrome or Chromium (required for Speech Recognition).
- **API Keys**:
  - Anthropic API key (with Claude Opus 5.5 and Claude Fable 5.2 access).
  - OpenAI API key (optional, for image diffusion finishing).

---

## 🛠️ 2. Environment Setup

### 2.1 Install Python Packages
```bash
pip install anthropic requests
```
*(Note: `build.py` uses only Python standard library modules. `anthropic` is required by `server.py` and `preflight.py`)*.

### 2.2 Configure API Credentials
Create `config.json` in the root of the project (`AlexAI/config.json`):

```json
{
  "anthropic_api_key": "sk-ant-api03-...",
  "model": "claude-opus-5-5",
  "fable_model": "claude-fable-5-2",
  "openai_api_key": "sk-...",
  "image_model": "gpt-image-2.6-sunburst"
}
```

> [!WARNING]
> Never place `config.json` inside the `viewer/` folder. It must remain in the project root to guarantee it cannot be fetched over HTTP.

---

## 📁 3. Index Your Notes

1. Place your markdown notes into the `notes/` directory.
2. Run the standard library indexer:
   ```bash
   python build.py
   ```
3. Verify that `viewer/graph-data.js` has been created with `const GRAPH = { nodes: [...], links: [...] }`.

---

## 🌐 4. Launch the Server

Start the local server bound to `127.0.0.1:4700`:

```bash
python server.py
```

Open your browser to:
[http://127.0.0.1:4700/index.html](http://127.0.0.1:4700/index.html)

---

## 🧪 5. Run Live Preflight Verification

In a second terminal window, run the zero-mock verification suite:

```bash
python preflight.py
```

Expected output:
```text
[✓] Server is up and serving viewer
[✓] Graph data loads with 30 nodes
[✓] /chat returns valid response with 2 source nodes
[✓] Anthropic API key is valid
[✓] Model claude-opus-5-5 is reachable
[✓] /remember writes and retrieves note successfully
[✓] Served files match disk files
[✓] config.json is completely inaccessible to browser
[✓] ?mute=1 speech suppression verified
Summary: 9 pass, 0 fail, 0 warn
Verdict: CLEAN
```

---

## 🎬 6. First Demo Script (On-Camera Test)

1. Open `http://127.0.0.1:4700/index.html`.
2. Click anywhere on the screen to initialize audio. Jarvis greets: *"Hello, sir."*
3. Say: **"Build me a mechanical watch movement."**
   - Jarvis replies: *"On the bench, sir."*
   - Stage overlay opens, parts stream in one by one and assemble themselves.
4. When finished, say: **"Pull it apart."**
   - The model explodes into space, camera frames the stack, and collision-free labels appear.
5. Say: **"Make the rotor rose gold."**
   - Jarvis answers immediately, updates only the rotor part without moving the camera or reloading other parts.
6. Say: **"Photograph it."**
   - A studio product photo renders and fades smoothly onto the screen.
7. Say: **"How much did that cost?"**
   - Jarvis reports the exact dollar amount calculated from token logs.
