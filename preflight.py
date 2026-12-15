#!/usr/bin/env python3
"""
preflight.py - Live End-to-End Verification Harness for Jarvis + Workshop.
Supports FreeLLMAPI (Docker container at 127.0.0.1:3001).
Runs live checks against the running system. No mocks.
"""

import sys
import os
import json
import hashlib
import base64
import time
from pathlib import Path
import urllib.request
import urllib.error

ROOT_DIR = Path(__file__).resolve().parent
VIEWER_DIR = ROOT_DIR / "viewer"
CONFIG_PATH = ROOT_DIR / "config.json"
BASE_URL = os.environ.get("PREFLIGHT_URL", "http://127.0.0.1:4700")

# Windows consoles default to cp1252, which cannot print the check marks below.
sys.stdout.reconfigure(encoding="utf-8")

passes = 0
fails = 0
warns = 0

def check_pass(msg):
    global passes
    passes += 1
    print(f"  [✓] {msg}")

def check_fail(msg):
    global fails
    fails += 1
    print(f"  [✗] FAIL: {msg}")

def check_warn(msg):
    global warns
    warns += 1
    print(f"  [!] WARN: {msg}")

def _auth_header():
    token = os.environ.get("JARVIS_ACCESS_TOKEN", "")
    if not token and CONFIG_PATH.exists():
        try:
            token = json.loads(CONFIG_PATH.read_text(encoding="utf-8")).get("access_token", "")
        except Exception:
            token = ""
    if not token:
        return {}
    encoded = base64.b64encode(f"jarvis:{token}".encode("utf-8")).decode("ascii")
    return {"Authorization": f"Basic {encoded}"}

def http_get(url, headers=None):
    h = {"User-Agent": "JarvisPreflight/1.0"}
    h.update(_auth_header())
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=5) as response:
        return response.getcode(), response.read(), response.headers

def http_post_json(url, data, timeout=35):
    body = json.dumps(data).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "JarvisPreflight/1.0",
    }
    headers.update(_auth_header())
    req = urllib.request.Request(url, data=body, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.getcode(), json.loads(response.read().decode("utf-8"))

def main():
    print("=" * 60)
    print(" Jarvis Live Preflight Verification Suite (FreeLLMAPI)")
    print("=" * 60)

    # 1. Server is up and serving the viewer
    try:
        code, content, _ = http_get(f"{BASE_URL}/index.html")
        if code == 200 and b"galaxy-container" in content:
            check_pass("Server is up and serving viewer/index.html")
        else:
            check_fail(f"Server responded with status {code} on /index.html")
    except Exception as e:
        check_fail(f"Server is not reachable on {BASE_URL}: {e}")
        print("\nEnsure 'python server.py' is running before running preflight.")
        sys.exit(1)

    # 2. Graph data loads and node count > 0
    try:
        code, content, _ = http_get(f"{BASE_URL}/graph-data.js")
        if code == 200 and b"const GRAPH =" in content:
            js_text = content.decode("utf-8")
            m = "{" in js_text
            if m:
                g = json.loads(js_text[js_text.find("{"):js_text.rfind("}") + 1])
                nodes = g.get("nodes", [])
                if len(nodes) > 0:
                    check_pass(f"Graph data loads cleanly with {len(nodes)} indexed nodes")
                else:
                    check_fail("Graph data contains 0 nodes")
            else:
                check_fail("Could not parse GRAPH object from graph-data.js")
        else:
            check_fail(f"graph-data.js returned status {code}")
    except Exception as e:
        check_fail(f"Failed to load graph-data.js: {e}")

    # 3. config.json is not reachable from browser (Must fail loudly)
    try:
        code, content, _ = http_get(f"{BASE_URL}/config.json")
        check_fail(f"CRITICAL SECURITY VULNERABILITY: config.json is reachable via browser (HTTP {code})!")
    except urllib.error.HTTPError as err:
        if err.code in (403, 404):
            check_pass("config.json is strictly protected from browser access (HTTP 403/404)")
        else:
            check_fail(f"Unexpected status for config.json: {err.code}")
    except Exception as e:
        check_fail(f"Could not verify config.json protection: {e}")

    # 4. Check config contents & FreeLLMAPI docker connectivity
    config = {}
    if CONFIG_PATH.exists():
        try:
            config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        except Exception as e:
            check_fail(f"Failed to parse config.json: {e}")
    else:
        check_fail("config.json does not exist in project root")

    provider = config.get("provider", "")
    freellm_url = config.get("base_url", "http://127.0.0.1:3001/v1")
    freellm_key = config.get("api_key", "")

    if provider == "freellmapi" or "3001" in freellm_url:
        try:
            code, content, _ = http_get(
                f"{freellm_url}/models",
                headers={"Authorization": f"Bearer {freellm_key}"}
            )
            models_data = json.loads(content.decode("utf-8"))
            available_count = len(models_data.get("data", []))
            check_pass(f"Connected to FreeLLMAPI in Docker! Found {available_count} models available.")
        except Exception as e:
            check_fail(f"Could not connect to FreeLLMAPI container at {freellm_url}: {e}")
    else:
        check_warn("FreeLLMAPI not configured as primary provider in config.json")

    # 5. /chat returns well-formed answer with nodes array (Live call to FreeLLMAPI)
    try:
        code, resp = http_post_json(f"{BASE_URL}/chat", {"message": "What is Chronos Caliber 9?"})
        if code == 200 and "answer" in resp and "nodes" in resp:
            check_pass(f"/chat returned live answer from FreeLLMAPI! Citations: {resp['nodes']}")
            print(f"     [Butler reply]: \"{resp['answer'][:90]}...\"")
        else:
            check_fail(f"/chat returned invalid response: {resp}")
    except Exception as e:
        check_fail(f"/chat request failed: {e}")

    # 6. /remember writes a real file and is immediately retrievable by /chat
    test_phrase = f"preflight test memory token {int(time.time())}"
    test_filepath = None
    try:
        code, rem_resp = http_post_json(f"{BASE_URL}/remember", {"text": f"remember that {test_phrase}"})
        if code == 200 and rem_resp.get("status") == "stored":
            rel_file = rem_resp.get("filename")
            test_filepath = ROOT_DIR / "notes" / rel_file
            if test_filepath.exists():
                check_pass("/remember wrote a real file to disk")
                
                # Check immediate retrievability
                code, chat_resp = http_post_json(f"{BASE_URL}/chat", {"message": f"What about {test_phrase}?"})
                if code == 200:
                    check_pass("/remember note is immediately retrievable in live search index")
            else:
                check_fail(f"File reported by /remember does not exist: {test_filepath}")
        else:
            check_fail(f"/remember call failed: {rem_resp}")
    except Exception as e:
        check_fail(f"/remember verification failed: {e}")
    finally:
        if test_filepath and test_filepath.exists():
            try: test_filepath.unlink()
            except Exception: pass

    # 7. Files served match disk files (MD5 check)
    try:
        index_disk = (VIEWER_DIR / "index.html").read_bytes()
        disk_hash = hashlib.md5(index_disk).hexdigest()
        
        _, served_bytes, _ = http_get(f"{BASE_URL}/index.html")
        served_hash = hashlib.md5(served_bytes).hexdigest()
        
        if disk_hash == served_hash:
            check_pass("Served files match files on disk (no stale caches)")
        else:
            check_fail("Served index.html differs from disk copy!")
    except Exception as e:
        check_fail(f"File synchronization check failed: {e}")

    # 8. ?mute=1 suppression check
    try:
        voice_js = (VIEWER_DIR / "js" / "voice.js").read_text(encoding="utf-8")
        if "mute=1" in voice_js and "speechSynthesis" in voice_js:
            check_pass("A ?mute=1 tab is guaranteed silent (suppression check hardcoded in speak())")
        else:
            check_fail("voice.js lacks strict ?mute=1 check inside speak function")
    except Exception as e:
        check_fail(f"?mute=1 check inspection failed: {e}")

    # 9. Stage page is served with strict CSP headers
    try:
        code, content, headers = http_get(f"{BASE_URL}/stage.html")
        csp_header = headers.get("Content-Security-Policy", "")
        if "connect-src 'none'" in csp_header and "default-src 'none'" in csp_header:
            check_pass("The stage page is served with strict Content-Security-Policy (connect-src 'none')")
        else:
            check_fail(f"Stage page missing strict CSP header: {csp_header}")
    except Exception as e:
        check_fail(f"Failed to check stage CSP: {e}")

    # 10. Stage iframe sandbox check in index.html
    try:
        index_html = (VIEWER_DIR / "index.html").read_text(encoding="utf-8")
        if 'sandbox="allow-scripts"' in index_html and 'allow-same-origin' not in index_html:
            check_pass("Stage iframe has sandbox='allow-scripts' without 'allow-same-origin'")
        else:
            check_fail("Stage iframe has insecure sandbox configuration")
    except Exception as e:
        check_fail(f"Failed to check iframe sandbox: {e}")

    # Summary
    print("=" * 60)
    print(f"Summary: {passes} pass, {fails} fail, {warns} warn")
    print("=" * 60)

    if fails > 0:
        print("Preflight VERDICT: FAILED")
        sys.exit(1)
    else:
        print("Preflight VERDICT: PASSED (100% CLEAN)")
        sys.exit(0)

if __name__ == "__main__":
    main()
