"""Opt-in live smoke test for the configured workshop model."""

import json
import sys
import threading
import time
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import server


def request_json(url, payload=None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if data else {}
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))


def main():
    class QuietHandler(server.JarvisServerHandler):
        def log_message(self, format, *args):
            pass

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        job = request_json(
            f"http://127.0.0.1:{port}/build",
            {"prompt": "a simple adjustable desk lamp with a round base, one arm, and a conical shade"},
        )
        build_id = job["build_id"]
        deadline = time.monotonic() + 100
        result = None
        while time.monotonic() < deadline:
            time.sleep(3)
            result = request_json(f"http://127.0.0.1:{port}/build/{build_id}/poll?after=0")
            if result["status"] != "building":
                break
        if not result or result["status"] == "building":
            raise RuntimeError("Workshop build timed out")
        if result["status"] != "completed":
            raise RuntimeError(result.get("error") or "Workshop build failed")
        if not result.get("parts"):
            raise RuntimeError("Workshop completed without parts")
        print(f"LIVE BUILD PASSED: {len(result['parts'])} parts")
        for part in result["parts"]:
            print(f"- {part['name']}: {len(part['code'])} code characters")
    finally:
        httpd.shutdown()
        httpd.server_close()


if __name__ == "__main__":
    main()
