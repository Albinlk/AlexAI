# Testing, Preflight & Drill Specification

## 1. Zero-Mock Testing Philosophy

> Preflight makes real calls against the running system instead of relying on mocks: the costly failures are the ones where every unit test is green but a real end-to-end path is broken.

Both `preflight.py` and `drill.py` run against real running server instances, real network sockets, real Anthropic and OpenAI API credentials, and real browser assets. If any check fails, the script exits with non-zero status code and blocks deployment.

---

## 2. Preflight Test Harness (`preflight.py`)

`preflight.py` verifies the foundational integrity of the entire platform.

### Check Suite Specification

| Check # | Name | Verification Method | Expected Outcome |
| :---: | :--- | :--- | :--- |
| **01** | **Server Up & Serving** | HTTP `GET http://127.0.0.1:4700/index.html` | Status `200 OK`, HTML contains `<div id="galaxy">` |
| **02** | **Graph Data Loaded** | Inspect `viewer/graph-data.js` | JSON parses correctly, `nodes.length > 0`, `links` is array |
| **03** | **Live Chat Verification** | `POST /chat` with `{"message": "summarize notes"}` | Returns `200 OK` with valid `answer` string and populated `nodes` array |
| **04** | **API Key Validity** | Minimal Anthropic Messages API call (`max_tokens: 1`) | Authenticates successfully without HTTP 401/403 |
| **05** | **Model Reachability** | Call Anthropic Models API for `model` specified in `config.json` | Model exists and is accessible; fails with model ID if unreachable |
| **06** | **Live Memory Round-Trip** | `POST /remember` with test sentence, followed by `POST /chat` querying it | Note writes to `captures/`, is retrievable in subsequent chat, and is cleaned up |
| **07** | **Served vs Disk Sync** | Compare MD5 hash of `viewer/stage.html` on disk vs HTTP GET response | Hashes match exactly (detects stale caching) |
| **08** | **Config Leak Guard** | HTTP `GET http://127.0.0.1:4700/config.json` | Must return `403 Forbidden` or `404 Not Found` (FAILS LOUDLY if 200) |
| **09** | **Mute Tab Enforcement** | Verify JavaScript `speak()` function contains strict `?mute=1` early return | Confirmed present in `viewer/js/voice.js` |

### Preflight Growth Checks (Part Two Extensions)
| Check # | Name | Verification Method | Expected Outcome |
| :---: | :--- | :--- | :--- |
| **10** | **Fable Model Reachable** | Anthropic Models API query for `fable_model` (`claude-fable-5-2`) | Key possesses authorization for Fable model |
| **11** | **Stage Sandbox Seal** | Verify `iframe` has `sandbox="allow-scripts"` and lacks `allow-same-origin` | Strictly validated in `viewer/index.html` |
| **12** | **Stage CSP Headers** | Check HTTP response headers of `GET /stage.html` | Contains `connect-src 'none'` and strict CSP directive |
| **13** | **OpenAI Key Check** | Minimal test call to OpenAI API if key configured | Returns 200 (if missing, emits `WARN` rather than failing) |
| **14** | **No Orphan Test Builds** | Verify `builds/` directory contains no lingering temporary artifacts | Clean state confirmed |

### Output Verdict Format
```text
[✓] Server is up and serving viewer
[✓] Graph data loads with 34 nodes
[✓] /chat returns valid response with 2 source nodes
[✓] Anthropic API key is valid
[✓] Model claude-opus-5-5 is reachable
[✓] /remember writes and retrieves note successfully
[✓] Served files match disk files (hash match)
[✓] config.json is completely inaccessible to browser
[✓] ?mute=1 speech suppression verified
[✓] Claude Fable 5.2 model reachable
[✓] Stage sandbox and CSP seal intact
[!] OpenAI API key missing (Optional: Image features disabled)

==================================================
Summary: 11 pass, 0 fail, 1 warn
Verdict: CLEAN
==================================================
```

---

## 3. The Workshop Drill (`drill.py`)

Run prior to any recording, demo, or production release.

### 3.1 Offline Checks (Fast, Zero API Calls)
1. **Stream Parser Fuzzing**: Feeds a synthetic Fable 5.2 stream into the part parser, cutting the stream at every single character offset (0 to $N$). Verifies that the state machine never crashes, leaks unterminated strings, or drops complete parts.
2. **Part Replacement Test**: Simulates sending a part named `"rotor"` twice with different geometry. Confirms old meshes and event listeners are disposed and replaced.
3. **Voice Route Dispatcher Test**: Asserts that `"build me a watch movement"` dispatches to `/build` while `"build me a landing page"` routes to `/chat`.
4. **Lettering Cache Invalidation**: Confirms that when a part with `W.text("INITIAL")` is replaced by a part with `W.text("REVISED")`, the lettering collector removes `"INITIAL"` and stores `"REVISED"`.

### 3.2 Live Drill (End-to-End Without Traces)
1. Builds a small test object (`"desk lamp"`).
2. Executes one live modification (`"make the base black"`).
3. Triggers teardown (`"pull it apart"`).
4. Exports STL files and takes one beauty snapshot.
5. Deletes all generated test files, receipts, and build records, leaving zero traces.

---

## 4. Cost Accounting & Receipts

Every API call to Anthropic and OpenAI records token usage and calculates exact financial cost in `builds/receipts.jsonl`:

- **Claude Opus 5.5**: Input tokens, Output tokens, Thinking tokens.
- **Claude Fable 5.2**: Input tokens, Output tokens, Cache read/write tokens.
- **OpenAI Image Edits**: Per-image flat fee based on resolution (1536x1024).

When user asks *"how much did that cost"*, the voice router sums the session total from the receipt file and speaks:
> *"That build consumed one dollar and forty-two cents across two models, sir."*
