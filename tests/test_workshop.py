import json
import os
import sys
import tempfile
import threading
import unittest
from unittest import mock
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

# Importable both from the repo root and through `unittest discover -s tests`.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import server


ROOT = Path(__file__).resolve().parents[1]


class WorkshopTests(unittest.TestCase):
    def test_part_stream_parser_emits_executable_part(self):
        job = {"title": "Untitled", "parts": [], "say": None, "wait_line": None}
        state = {"part": None, "code": []}
        lines = [
            "//@title Test Mechanism",
            "//@part rotor | Installing rotor",
            "const mesh = new THREE.Mesh();",
            "W.add(mesh, { explode: [1, 0, 0], label: 'Rotor' });",
            "//@end",
            "//@say Assembly complete.",
        ]
        for line in lines:
            server.parse_part_stream_line(job, line, state)
        self.assertEqual(job["title"], "Test Mechanism")
        self.assertEqual(len(job["parts"]), 1)
        self.assertEqual(job["parts"][0]["name"], "rotor")
        self.assertIn("W.add", job["parts"][0]["code"])
        self.assertEqual(job["say"], "Assembly complete.")

    def test_frontend_starts_and_polls_builds(self):
        html = (ROOT / "viewer" / "index.html").read_text(encoding="utf-8")
        self.assertIn("fetch('/build'", html)
        self.assertIn("/poll?after=", html)
        self.assertIn("type: 'EXECUTE_PART'", html)
        self.assertIn("allow_vision: allowVision", html)
        self.assertIn("window.confirm", html)
        self.assertIn("getDisplayMedia", html)

    def test_frontend_lists_and_restores_recent_builds(self):
        html = (ROOT / "viewer" / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="recent-builds-btn"', html)
        self.assertIn("fetch('/builds')", html)
        self.assertIn("async function restoreBuild(build)", html)
        self.assertIn("resetStage(build.title", html)

    def test_stage_supports_replacement_and_finishes(self):
        stage = (ROOT / "viewer" / "stage.html").read_text(encoding="utf-8")
        self.assertIn("partsRegistry.get(name)", stage)
        self.assertIn("tickCallbacks.splice", stage)
        self.assertIn("STAGE_RENDER_REQUEST", stage)
        self.assertIn("btn-miniature", stage)
        self.assertIn("isWrappedFunction", stage)
        self.assertIn("...options", stage)
        self.assertIn("updatePartLabels", stage)
        self.assertIn("Keep the previous part visible", stage)
        self.assertIn("MAX_SCENE_TRIANGLES", stage)

    def test_no_misleading_procedural_watch_fallback(self):
        source = (ROOT / "server.py").read_text(encoding="utf-8")
        self.assertNotIn("Fallback procedural parts generation", source)
        self.assertIn('job["status"] = "failed"', source)

    def test_generated_code_guard(self):
        self.assertIn("forbidden browser capability", server.validate_generated_code("fetch('/x'); W.add(x)"))
        self.assertIn("unbounded loop", server.validate_generated_code("while(true){} W.add(x)"))
        self.assertIn("does not register", server.validate_generated_code("const x = new THREE.Group();"))
        self.assertIsNone(server.validate_generated_code("const x = new THREE.Group(); W.add(x);"))

    def test_build_job_round_trip_persistence(self):
        original_jobs_dir = server.JOBS_DIR
        try:
            with tempfile.TemporaryDirectory() as directory:
                server.JOBS_DIR = Path(directory)
                job = {
                    "id": "bld_1234abcd",
                    "title": "Persistence Test",
                    "status": "completed",
                    "parts": [{"name": "base", "code": "W.add(x)"}],
                }
                server.persist_job(job)
                server.BUILD_JOBS.pop(job["id"], None)
                loaded = server.load_persisted_job(job["id"])
                self.assertEqual(loaded["title"], "Persistence Test")
                self.assertEqual(loaded["parts"][0]["name"], "base")
        finally:
            server.JOBS_DIR = original_jobs_dir

    def test_guard_ignores_comments_and_strings(self):
        code = "// cut the date window\nconst m = new THREE.Group(); W.add(m, { label: 'window frame' });"
        self.assertIsNone(server.validate_generated_code(code))
        self.assertIn("forbidden", server.validate_generated_code("globalThis.x = 1; W.add(x)"))

    def test_stream_text_reads_sse_and_plain_json(self):
        sse = [
            b'data: {"choices":[{"delta":{"content":"//@part a | b\\n"}}]}\n',
            b"\n",
            b'data: {"choices":[]}\n',
            b'data: {"choices":[{"delta":{"content":"W.add(x)"}}]}\n',
            b"data: [DONE]\n",
        ]
        self.assertEqual("".join(server.iter_stream_text(sse)), "//@part a | b\nW.add(x)")
        plain = [b'{"choices":[{"message":{"content":"whole reply"}}]}']
        self.assertEqual(list(server.iter_stream_text(plain)), ["whole reply"])

    def test_prompt_documents_every_kit_function(self):
        stage = (ROOT / "viewer" / "stage.html").read_text(encoding="utf-8")
        for name in ("add", "text", "floorplan", "furniture", "roof", "roundedBox", "gear", "tube", "onTick"):
            self.assertIn(f"W.{name}(", server.FABLE_BUILDER_SYSTEM_PROMPT)
            self.assertIn(f"      {name}(", stage)

    def test_plans_get_the_architect_prompt(self):
        architect, craftsman = server.ARCHITECT_SYSTEM_PROMPT, server.FABLE_BUILDER_SYSTEM_PROMPT
        self.assertIn("W.floorplan(", architect)
        self.assertIn("//@part", architect)
        self.assertIs(server.builder_prompt({"prompt": "a two-bedroom house", "parts": []}), architect)
        self.assertIs(server.builder_prompt({"prompt": "a desk lamp", "parts": []}), craftsman)
        # A change to a plan keeps the Architect, whatever the build was called.
        plan = {"prompt": "my place", "parts": [{"name": "house", "code": "W.floorplan({rooms: []})"}]}
        self.assertIs(server.builder_prompt(plan), architect)

    def test_receipt_summary_totals_the_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "receipts.jsonl"
            rows = ['{"input_tokens": 10, "output_tokens": 5, "seconds": 1.5}', "not json", '{"seconds": 2}']
            log.write_text("\n".join(rows) + "\n", encoding="utf-8")
            with mock.patch.object(server, "RECEIPTS_PATH", log):
                self.assertEqual(server.receipt_summary(), {"calls": 2, "tokens": 15, "seconds": 3.5})
            with mock.patch.object(server, "RECEIPTS_PATH", Path(tmp) / "none.jsonl"):
                self.assertEqual(server.receipt_summary()["calls"], 0)

    def test_stage_has_ao_pass_and_hologram_with_vendored_files(self):
        stage = (ROOT / "viewer" / "stage.html").read_text(encoding="utf-8")
        for needle in ("new GTAOPass(", "holoMaterial", "'BUILD_DONE'"):
            self.assertIn(needle, stage)
        for name in ("postprocessing/GTAOPass.js", "shaders/GTAOShader.js", "shaders/PoissonDenoiseShader.js", "math/SimplexNoise.js"):
            self.assertTrue((ROOT / "viewer" / "vendor" / "three" / "examples" / "jsm" / name).exists(), name)

    def test_stage_commands_reach_the_stage(self):
        page = (ROOT / "viewer" / "index.html").read_text(encoding="utf-8")
        stage = (ROOT / "viewer" / "stage.html").read_text(encoding="utf-8")
        for message in ("PULL_APART", "PUT_TOGETHER", "ROOF_ON", "ROOF_OFF"):
            self.assertIn(f"'{message}'", page)
            self.assertIn(f"'{message}'", stage)

    def test_change_and_repair_requests_carry_the_current_code(self):
        job = {"title": "Lamp", "parts": [
            {"name": "base", "code": "BASE_CODE"}, {"name": "shade", "code": "SHADE_CODE"},
        ]}
        change = server.build_request(job, "make it taller", "change")
        self.assertIn("make it taller", change)
        self.assertIn("BASE_CODE", change)
        self.assertIn("SHADE_CODE", change)
        # A request that names a part sends that part's code and only the names of the rest.
        named = server.build_request(job, "make the shade gold", "change")
        self.assertIn("SHADE_CODE", named)
        self.assertNotIn("BASE_CODE", named)
        self.assertIn("//@part base | unchanged", named)
        failure = {"name": "shade", "error": "x is not defined", "code": "SHADE_CODE"}
        repair = server.build_request(job, "", "repair", [failure])
        self.assertIn("x is not defined", repair)
        self.assertEqual(repair.count("SHADE_CODE"), 1)  # as the failed part, not as a working one


class HandlerTests(unittest.TestCase):
    """Real HTTP requests against the handler, with notes and viewer in a temp folder."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.saved = (server.NOTES_DIR, server.VIEWER_DIR, server.JOBS_DIR)
        server.NOTES_DIR, server.VIEWER_DIR, server.JOBS_DIR = root / "notes", root / "viewer", root / "jobs"
        server.VIEWER_DIR.mkdir()
        (server.VIEWER_DIR / "index.html").write_text("ok", encoding="utf-8")
        server.write_graph({"nodes": [], "links": []})

        class QuietHandler(server.JarvisServerHandler):
            def log_message(self, format, *args):
                pass

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
        self.base = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        server.NOTES_DIR, server.VIEWER_DIR, server.JOBS_DIR = self.saved
        os.environ.pop("JARVIS_ACCESS_TOKEN", None)
        self.tmp.cleanup()

    def request(self, path, payload=None, headers=None):
        """Return (status, parsed JSON body or None)."""
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        merged = {"Content-Type": "application/json"} if data else {}
        merged.update(headers or {})
        req = urllib.request.Request(self.base + path, data=data, headers=merged)
        try:
            with urllib.request.urlopen(req, timeout=5) as response:
                status, body = response.status, response.read()
        except urllib.error.HTTPError as err:
            status, body = err.code, err.read()
        try:
            return status, json.loads(body)
        except ValueError:
            return status, None

    def test_remember_never_overwrites_and_survives_js_in_notes(self):
        text = "the vault code is }); and more"
        _, first = self.request("/remember", {"text": text})
        _, second = self.request("/remember", {"text": text})
        self.assertNotEqual(first["filename"], second["filename"])
        self.assertEqual(len(list((server.NOTES_DIR / "captures").glob("*.md"))), 2)
        # The "});" inside the note must not break the graph parse.
        self.assertEqual([n["id"] for n in server.read_graph()["nodes"]], [0, 1])

    def test_upload_note_never_overwrites(self):
        self.request("/upload-note", {"filename": "plan.md", "content": "# One"})
        self.request("/upload-note", {"filename": "plan.md", "content": "# Two"})
        bodies = sorted(p.read_text(encoding="utf-8") for p in (server.NOTES_DIR / "captures").glob("*.md"))
        self.assertEqual(bodies, ["# One", "# Two"])

    def test_search_reads_past_the_excerpt(self):
        self.request("/upload-note", {"filename": "long.md", "content": "# Long\n" + "filler " * 200 + "zanzibar"})
        self.request("/upload-note", {"filename": "other.md", "content": "# Other\nnothing here"})
        hits = server.score_notes_against_query("zanzibar")
        self.assertEqual([n["label"] for n in hits], ["Long"])

    def test_unknown_build_is_404(self):
        status, body = self.request("/build/bld_00000000/poll?after=abc")
        self.assertEqual(status, 404)
        self.assertEqual(body["error"], "Build not found")

    def test_cross_site_posts_are_refused(self):
        status, _ = self.request("/remember", {"text": "x"}, {"Origin": "https://evil.example"})
        self.assertEqual(status, 403)
        status, _ = self.request("/remember", {"text": "x"}, {"Content-Type": "text/plain"})
        self.assertEqual(status, 415)
        self.assertFalse((server.NOTES_DIR / "captures").exists())

    def test_healthz_is_open_while_everything_else_needs_the_token(self):
        os.environ["JARVIS_ACCESS_TOKEN"] = "secret"
        self.assertEqual(self.request("/healthz")[0], 200)
        self.assertEqual(self.request("/index.html")[0], 401)

    def test_library_files_are_public_and_readable_by_the_sandboxed_stage(self):
        (server.VIEWER_DIR / "vendor").mkdir()
        (server.VIEWER_DIR / "vendor" / "lib.js").write_text("export {};", encoding="utf-8")
        os.environ["JARVIS_ACCESS_TOKEN"] = "secret"
        with urllib.request.urlopen(self.base + "/vendor/lib.js", timeout=5) as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(response.headers["Access-Control-Allow-Origin"], "*")
        self.assertEqual(self.request("/vendor/../index.html")[0], 401)

    def test_chat_streams_the_answer_and_logs_its_timing(self):
        def fake_call(messages, **kwargs):
            self.assertTrue(kwargs["stream"])
            return fake_stream("Answer: The vault ", "is in ", "the cellar. It is locked."), "test-model"

        saved = (server.call_with_model_fallback, server.RECEIPTS_PATH)
        server.call_with_model_fallback = fake_call
        server.RECEIPTS_PATH = Path(self.tmp.name) / "receipts.jsonl"
        try:
            req = urllib.request.Request(
                self.base + "/chat",
                data=json.dumps({"message": "where is the vault", "session": "t", "stream": True}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=5) as response:
                items = [json.loads(line) for line in response.read().decode("utf-8").splitlines()]
            receipt = json.loads(server.RECEIPTS_PATH.read_text(encoding="utf-8"))
        finally:
            server.call_with_model_fallback, server.RECEIPTS_PATH = saved
            server.HISTORIES.pop("t", None)
        self.assertEqual(items[0], {"nodes": []})
        self.assertEqual(items[-1], {"done": True})
        answer = "".join(item.get("delta", "") for item in items)
        self.assertEqual(answer, "The vault is in the cellar. It is locked.")
        self.assertEqual(receipt["action"], "chat")
        self.assertIsNotNone(receipt["first_chunk_seconds"])

    def test_rejected_part_gets_one_repair_pass(self):
        requests = []

        def fake_call(messages, **kwargs):
            requests.append(messages[0]["content"])
            body = "fetch('/x'); W.add(m);" if len(requests) == 1 else "const m = new THREE.Group(); W.add(m);"
            title = "//@title Renamed By Repair\n" if len(requests) == 2 else ""
            return fake_stream(f"{title}//@part base | Turning the base\n{body}\n//@end\n"), "test-model"

        job = {"id": "bld_0000abcd", "title": "Lamp", "status": "building", "parts": []}
        server.BUILD_JOBS[job["id"]] = job
        saved = (server.call_with_model_fallback, server.load_config, server.RECEIPTS_PATH)
        server.call_with_model_fallback, server.load_config = fake_call, lambda: {}
        server.RECEIPTS_PATH = Path(self.tmp.name) / "receipts.jsonl"
        try:
            server.run_stream_build(job["id"], "a lamp")
        finally:
            server.call_with_model_fallback, server.load_config, server.RECEIPTS_PATH = saved
            server.BUILD_JOBS.pop(job["id"], None)
        self.assertEqual(job["status"], "completed")
        self.assertEqual([part["name"] for part in job["parts"]], ["base"])
        self.assertEqual(len(requests), 2)
        self.assertIn("forbidden browser capability: fetch", requests[1])
        self.assertEqual(job["title"], "Lamp")  # a repair does not rename the build

    def test_repair_endpoint_tries_each_part_once(self):
        job = {
            "id": "bld_0000beef", "title": "Lamp", "status": "completed",
            "parts": [{"name": "base", "code": "W.add(x)"}],
        }
        server.BUILD_JOBS[job["id"]] = job
        calls, started = [], threading.Event()
        saved = server.run_stream_build
        server.run_stream_build = lambda *args: (calls.append(args), started.set())
        body = {"failures": [{"name": "base", "message": "x is not defined"}, {"name": "ghost", "message": "?"}]}
        try:
            _, first = self.request(f"/build/{job['id']}/repair", body)
            started.wait(2)
            busy, _ = self.request(f"/build/{job['id']}/repair", body)
            job["status"] = "completed"
            _, second = self.request(f"/build/{job['id']}/repair", body)
        finally:
            server.run_stream_build = saved
            server.BUILD_JOBS.pop(job["id"], None)
        self.assertEqual(first, {"status": "repairing", "parts": ["base"]})
        self.assertEqual(busy, 409)
        self.assertEqual(second["status"], "skipped")
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][3][0]["error"], "x is not defined")

    def test_say_routes_edits_to_change_and_questions_to_talk(self):
        job = {"id": "bld_0000cafe", "title": "Villa", "status": "completed",
               "parts": [{"name": "sofa", "code": "W.add(x)"}]}
        server.BUILD_JOBS[job["id"]] = job
        saved = (server.run_stream_build, server.call_with_model_fallback)
        server.run_stream_build = lambda *args: None
        server.call_with_model_fallback = lambda *args, **kwargs: ("It is made of wood.", "test-model")
        try:
            actions = {}
            for message in ("move the sofa left", "can you please make the roof red", "bigger windows",
                            "what is this made of", "tell me about the budget", "make a desk lamp",
                            "build a desk lamp", "make a bigger sofa"):
                job["status"] = "completed"
                _, body = self.request(f"/build/{job['id']}/say", {"message": message})
                actions[message] = body["action"]
        finally:
            server.run_stream_build, server.call_with_model_fallback = saved
            server.BUILD_JOBS.pop(job["id"], None)
        self.assertEqual(actions, {
            "move the sofa left": "change", "can you please make the roof red": "change",
            "bigger windows": "change", "what is this made of": "talk", "tell me about the budget": "talk",
            "make a desk lamp": "new", "build a desk lamp": "new", "make a bigger sofa": "change",
        })

    def test_failed_change_keeps_the_finished_build(self):
        def fake_call(messages, **kwargs):
            return fake_stream(""), "test-model"  # the model returns no parts

        job = {"id": "bld_0000f00d", "title": "Lamp", "status": "building",
               "parts": [{"name": "base", "code": "W.add(x)"}]}
        server.BUILD_JOBS[job["id"]] = job
        saved = (server.call_with_model_fallback, server.load_config, server.RECEIPTS_PATH)
        server.call_with_model_fallback, server.load_config = fake_call, lambda: {}
        server.RECEIPTS_PATH = Path(self.tmp.name) / "receipts.jsonl"
        try:
            server.run_stream_build(job["id"], "make the base gold", "change")
        finally:
            server.call_with_model_fallback, server.load_config, server.RECEIPTS_PATH = saved
            server.BUILD_JOBS.pop(job["id"], None)
        self.assertEqual(job["status"], "completed")
        self.assertIsNone(job.get("error"))
        self.assertEqual(len(job["parts"]), 1)


class HardeningTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.saved = {
            "NOTES_DIR": server.NOTES_DIR,
            "VIEWER_DIR": server.VIEWER_DIR,
            "JOBS_DIR": server.JOBS_DIR,
            "load_config": server.load_config,
        }
        server.NOTES_DIR = self.root / "notes"
        server.VIEWER_DIR = (self.root / "viewer").resolve()
        server.JOBS_DIR = self.root / "builds" / "jobs"
        server.VIEWER_DIR.mkdir(parents=True)
        (server.VIEWER_DIR / "index.html").write_text("<html>ok</html>", encoding="utf-8")
        server.load_config = lambda: {}
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.JarvisServerHandler)
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        for key, value in self.saved.items():
            setattr(server, key, value)
        self.temp.cleanup()

    def test_encoded_traversal_and_config_return_403(self):
        for path in ("/vendor/%2e%2e/index.html", "/%63onfig.json"):
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(f"http://127.0.0.1:{self.port}{path}")
            self.assertEqual(ctx.exception.code, 403)
            ctx.exception.close()

    def test_malformed_json_and_non_dict_return_400(self):
        for raw in (b"{bad", b"[1, 2, 3]"):
            req = urllib.request.Request(
                f"http://127.0.0.1:{self.port}/build",
                data=raw,
                headers={"Content-Type": "application/json"},
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(req)
            self.assertEqual(ctx.exception.code, 400)
            ctx.exception.close()

    def test_ssrf_image_url_validation(self):
        with self.assertRaises(ValueError):
            server._validate_image_fetch_url("file:///etc/passwd", "https://api.example.com/v1")
        with self.assertRaises(ValueError):
            server._validate_image_fetch_url("http://169.254.169.254/latest", "https://api.example.com/v1")
        with self.assertRaises(ValueError):
            server._validate_image_fetch_url("http://127.0.0.1:4700/secret", "https://api.example.com/v1")
        # Configured local image_base_url host is allowed
        self.assertEqual(
            server._validate_image_fetch_url("http://127.0.0.1:3001/img.png", "http://127.0.0.1:3001/v1"),
            "http://127.0.0.1:3001/img.png",
        )

    def test_restore_poll_deduplicates_repaired_parts(self):
        job = {
            "id": "bld_1234abcd",
            "status": "completed",
            "title": "Watch",
            "parts": [
                {"index": 0, "name": "base", "status_text": "old", "code": "bad()"},
                {"index": 1, "name": "dial", "status_text": "ok", "code": "W.add()"},
                {"index": 2, "name": "base", "status_text": "fixed", "code": "W.add()"},
            ],
        }
        server.BUILD_JOBS[job["id"]] = job
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/build/{job['id']}/poll?after=0") as resp:
                data = json.loads(resp.read().decode("utf-8"))
        finally:
            server.BUILD_JOBS.pop(job["id"], None)
        self.assertEqual([p["name"] for p in data["parts"]], ["base", "dial"])
        self.assertEqual(data["parts"][0]["code"], "W.add()")
        self.assertEqual(data["next"], 3)  # the client continues after every stored version

    def test_build_py_keeps_id_equal_index_on_read_error(self):
        import build as notes_build
        notes = self.root / "notes_build_test"
        notes.mkdir()
        (notes / "a-first.md").write_text("# First\nHello", encoding="utf-8")
        (notes / "b-broken.md").write_bytes(b"\xff\xfe\xfd")  # invalid UTF-8
        (notes / "c-third.md").write_text("# Third\nMentions First", encoding="utf-8")
        out_js = self.root / "graph.js"
        graph = notes_build.build_graph(str(notes), str(out_js))
        self.assertEqual([n["id"] for n in graph["nodes"]], [0, 1])
        self.assertEqual(graph["links"], [{"source": 1, "target": 0}])


class FakeStream(list):
    """Stands in for the HTTP response of a streamed model call."""

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def fake_stream(*chunks):
    """A streamed model reply that delivers the given text chunks."""
    events = [json.dumps({"choices": [{"delta": {"content": chunk}}]}) for chunk in chunks]
    return FakeStream([f"data: {event}".encode("utf-8") for event in events] + [b"data: [DONE]"])


if __name__ == "__main__":
    unittest.main()
