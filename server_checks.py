"""Exercise the complete HTTP path with a mock LM Studio server, no real inference."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from unittest.mock import patch

import app


class MockLMStudio(BaseHTTPRequestHandler):
    calls = []
    fail = False

    def log_message(self, *args):
        pass

    def send(self, body, status=200):
        encoded = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def do_GET(self):
        if self.path == "/v1/models":
            return self.send({"data": [{"id": "test-chat"}]})
        self.send({}, 404)

    def do_POST(self):
        payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.calls.append(payload)
        if self.fail:
            return self.send({"error": "Controlled failure"}, 500)
        self.assert_path = self.path
        supplied = json.loads(payload["messages"][1]["content"])
        ids = [s["id"] for s in supplied["sources"]]
        schema = payload["response_format"]["json_schema"]["name"]
        if schema == "evidence_selection":
            output = {"source_ids": ["B1"]}
        else:
            question = supplied["question"]
            days = "60" if "B1" in ids and "Priority" in question and "15 July" in question else "30"
            output = {"answer_days": days, "explanation": "Controlled test response", "citations": ids}
        self.send({"model": "test-chat", "choices": [{"finish_reason": "stop", "message": {
            "content": json.dumps(output)}}], "usage": {"prompt_tokens": 50, "completion_tokens": 10}})


class ServerChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        (root / "answer_key.json").write_bytes((app.ROOT / "answer_key.json").read_bytes())
        self.mock = ThreadingHTTPServer(("127.0.0.1", 0), MockLMStudio)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        self.patches = [patch("app.ROOT", root), patch("lmstudio.BASE_URL", f"http://127.0.0.1:{self.mock.server_port}/v1")]
        for item in self.patches:
            item.start()
        for server in (self.mock, self.server):
            threading.Thread(target=server.serve_forever, daemon=True).start()
        MockLMStudio.calls, MockLMStudio.fail = [], False

    def tearDown(self):
        for server in (self.server, self.mock):
            server.shutdown()
            server.server_close()
        for item in reversed(self.patches):
            item.stop()
        self.temp.cleanup()

    def request(self, path, body=None, origin=None):
        headers = {"Content-Type": "application/json"}
        if origin:
            headers["Origin"] = origin
        request = urllib.request.Request(f"http://127.0.0.1:{self.server.server_port}" + path,
            data=None if body is None else json.dumps(body).encode(), headers=headers)
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.read().decode()

    def test_all_cases_stream_and_save(self):
        status = json.loads(self.request("/api/status"))
        self.assertEqual(status["models"], ["test-chat"])
        for case in app.CASES:
            events = [json.loads(line) for line in self.request("/api/run", {"case_id": case["id"], "model": "test-chat"}).splitlines()]
            self.assertEqual(events[0]["type"], "metadata")
            self.assertEqual(events[0]["model"], "test-chat")
            self.assertEqual(events[-1]["type"], "complete")
            answers = [e for e in events if e["type"] == "answer"]
            self.assertEqual(len(answers), 3)
            self.assertEqual(answers[-1]["result"]["output"]["answer_days"], events[-1]["expected"]["days"])
        self.assertEqual(len(MockLMStudio.calls), 12)
        for payload in MockLMStudio.calls:
            self.assertEqual(payload["model"], "test-chat")
            self.assertEqual(payload["reasoning_effort"], "none")
            self.assertEqual(set(json.loads(payload["messages"][1]["content"])), {"question", "sources"})
        logs = list((app.ROOT / "runs").glob("*.json"))
        self.assertEqual(len(logs), 3)
        self.assertTrue(all(json.loads(p.read_text())["status"] == "complete" for p in logs))

    def test_missing_model_and_server_failure_are_visible(self):
        body = {"case_id": app.CASES[0]["id"], "model": "missing"}
        events = [json.loads(s) for s in self.request("/api/run", body).splitlines()]
        self.assertEqual(events[-1]["type"], "error")
        self.assertEqual(len(MockLMStudio.calls), 0)
        MockLMStudio.fail = True
        body["model"] = "test-chat"
        events = [json.loads(s) for s in self.request("/api/run", body).splitlines()]
        self.assertEqual(events[-1]["type"], "error")
        self.assertEqual(len(MockLMStudio.calls), 1)
        self.assertFalse(any(e["type"] == "answer" for e in events))

    def test_invalid_requests_and_cross_origin_are_rejected(self):
        for body, origin, code in [([], None, 400), ({"case_id": "bad", "model": "test-chat"}, None, 400),
                                  ({"case_id": app.CASES[0]["id"], "model": "test-chat"}, "https://example.com", 403)]:
            with self.subTest(body=body, origin=origin):
                with self.assertRaises(urllib.error.HTTPError) as caught:
                    self.request("/api/run", body, origin)
                self.assertEqual(caught.exception.code, code)


if __name__ == "__main__":
    unittest.main(verbosity=2)
