#!/usr/bin/env python3
"""
drill.py - The Workshop Drill (Prompt 15).
Offline checks against the real server code: part-stream parser fuzzing, security seal,
and receipt accounting. Zero model calls.
"""

import json
import sys
import tempfile
from pathlib import Path

import server

# Windows consoles default to cp1252, which cannot print the check marks below.
sys.stdout.reconfigure(encoding="utf-8")

ROOT_DIR = Path(__file__).resolve().parent
VIEWER_DIR = ROOT_DIR / "viewer"

failures = 0
passes = 0

def check_pass(msg):
    global passes
    passes += 1
    print(f"  [✓] {msg}")

def check_fail(msg):
    global failures
    failures += 1
    print(f"  [✗] FAIL: {msg}")

SAMPLE_STREAM = """
//@title Precision Watch Caliber
//@part main-plate | Milling brass main plate
(async function(THREE, W) {
  const geo = new THREE.CylinderGeometry(2, 2, 0.1, 64);
  const mat = W.metal('brass');
  W.add(new THREE.Mesh(geo, mat), { explode: [0, -1, 0], label: "Main Plate" });
})
//@end
//@part balance-wheel | Turning titanium balance wheel
(async function(THREE, W) {
  const geo = new THREE.TorusGeometry(1, 0.05, 16, 64);
  W.add(new THREE.Mesh(geo, W.metal('titanium')), { explode: [0, 1.2, 0], label: "Balance Wheel" });
})
//@end
//@say Movement assembly complete, sir.
"""

def parse_with_server(text):
    job = {"title": "", "parts": [], "say": None}
    state = {"part": None, "code": []}
    for line in text.split("\n"):
        server.parse_part_stream_line(job, line, state)
    return job

def test_stream_parser_fuzzing():
    """The real server parser must survive a stream cut at any character."""
    for i in range(len(SAMPLE_STREAM)):
        try:
            parse_with_server(SAMPLE_STREAM[:i])
        except Exception as e:
            check_fail(f"Stream parser crashed at offset {i}: {e}")
            return
    job = parse_with_server(SAMPLE_STREAM)
    if [p["name"] for p in job["parts"]] == ["main-plate", "balance-wheel"] and job["say"]:
        check_pass(f"server.py parser survived cuts at all {len(SAMPLE_STREAM)} offsets and emitted 2 parts")
    else:
        check_fail(f"Parser emitted unexpected parts: {job['parts']}")

def test_security_seal():
    index_html = (VIEWER_DIR / "index.html").read_text(encoding="utf-8")
    server_py = (ROOT_DIR / "server.py").read_text(encoding="utf-8")
    stage_html = (VIEWER_DIR / "stage.html").read_text(encoding="utf-8")

    if 'sandbox="allow-scripts"' in index_html and 'allow-same-origin' not in index_html:
        check_pass("Iframe sandbox enforces strict 'allow-scripts' without 'allow-same-origin'")
    else:
        check_fail("Iframe sandbox allows same origin or is missing allow-scripts!")

    if "connect-src 'none'" in server_py:
        check_pass("Server sends Content-Security-Policy with connect-src 'none'")
    else:
        check_fail("Server missing connect-src 'none' in Content-Security-Policy")

    if "GuardPassShader" in stage_html and "isnan" in stage_html:
        check_pass("Guard Pass shader active in Three.js post-processing pipeline")
    else:
        check_fail("Guard Pass shader missing from stage.html")

def test_receipts_accounting():
    """server.write_receipt appends one readable line per call (to a temp file, not builds/)."""
    original = server.RECEIPTS_PATH
    try:
        with tempfile.TemporaryDirectory() as directory:
            server.RECEIPTS_PATH = Path(directory) / "receipts.jsonl"
            server.write_receipt("build", "test-model", {"prompt_tokens": 1400, "completion_tokens": 3200})
            server.write_receipt("chat", "test-model")
            rows = [json.loads(line) for line in server.RECEIPTS_PATH.read_text(encoding="utf-8").splitlines()]
    finally:
        server.RECEIPTS_PATH = original
    if len(rows) == 2 and rows[0]["input_tokens"] == 1400 and rows[0]["output_tokens"] == 3200:
        check_pass("Receipt accounting verified: server.write_receipt logged 2 calls with token counts")
    else:
        check_fail(f"Unexpected receipts: {rows}")

def main():
    print("=" * 60)
    print(" Jarvis Workshop Drill (Prompt 15)")
    print("=" * 60)

    test_stream_parser_fuzzing()
    test_security_seal()
    test_receipts_accounting()

    print("=" * 60)
    print(f"Drill Summary: {passes} pass, {failures} fail")
    print("=" * 60)

    if failures > 0:
        print("Workshop Drill VERDICT: FAILED")
        sys.exit(1)
    print("Workshop Drill VERDICT: PASSED")

if __name__ == "__main__":
    main()
