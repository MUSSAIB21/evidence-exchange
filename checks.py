"""Small isolation and transport checks, use controlled responses, not a real LLM."""
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import urllib.error
import lmstudio
import start

from agents import ask_model, run_case

CASE = json.loads((Path(__file__).parent / "cases.json").read_text(encoding="utf-8"))[0]


class DemoChecks(unittest.TestCase):
    def test_evidence_isolation_and_transfer(self):
        seen = []
        def fake(role, question, sources, select=False, model=None):
            seen.append((role, sources, select))
            out = {"source_ids": ["B1"]} if select else {"answer_days": "30", "explanation": "Test", "citations": ["A1"]}
            return {"output": out}
        events = list(run_case(CASE, call=fake))
        self.assertEqual([[s["id"] for s in c[1]] for c in seen], [["A1"], ["B1", "B2"], ["A1", "B1"], ["A1", "B1", "B2"]])
        transferred = next(e for e in events if e["type"] == "message")["sources"]
        self.assertEqual(transferred, [CASE["agent_b"][0]])

    def test_empty_selection_does_not_leak_b_documents(self):
        seen = []
        def fake(role, question, sources, select=False, model=None):
            seen.append([s["id"] for s in sources])
            return {"output": {"source_ids": []} if select else {"answer_days": "30"}}
        list(run_case(CASE, call=fake))
        self.assertEqual(seen[2], ["A1"])

    def test_fresh_prompt_without_hidden_documents_or_answer_key(self):
        captured = []
        def transport(request, timeout):
            captured.append(json.loads(request.data))
            return io.BytesIO(json.dumps({"choices": [{"message": {"content": json.dumps({"answer_days": "30", "explanation": "Test", "citations": ["A1"]})}, "finish_reason": "stop"}]}).encode())
        with patch("lmstudio.urllib.request.urlopen", side_effect=transport):
            ask_model("Agent A", CASE["question"], CASE["agent_a"])
            ask_model("Agent A", CASE["question"], CASE["agent_a"])
        self.assertEqual(captured[0], captured[1])
        self.assertEqual(len(captured[0]["messages"]), 2)
        self.assertEqual(captured[0]["reasoning_effort"], "none")
        self.assertNotIn(CASE["agent_b"][0]["text"], json.dumps(captured))
        supplied = json.loads(captured[0]["messages"][1]["content"])
        self.assertEqual(set(supplied), {"question", "sources"})

    def test_inaccessible_citation_is_rejected(self):
        body = {"choices": [{"message": {"content": json.dumps({"answer_days": "60", "explanation": "Test", "citations": ["B1"]})}, "finish_reason": "stop"}]}
        with patch("lmstudio.urllib.request.urlopen", return_value=io.BytesIO(json.dumps(body).encode())):
            with self.assertRaisesRegex(ValueError, "could not see"):
                ask_model("Agent A", CASE["question"], CASE["agent_a"])

    def test_truncated_output_is_not_accepted(self):
        with patch("lmstudio.urllib.request.urlopen", return_value=io.BytesIO(b'{"choices":[{"finish_reason":"length"}]}')):
            with self.assertRaisesRegex(ValueError, "output limit"):
                ask_model("Agent A", CASE["question"], CASE["agent_a"])

    def test_failed_model_call_is_not_replaced(self):
        def fail(*args, **kwargs):
            raise TimeoutError("test timeout")
        iterator = run_case(CASE, call=fail)
        self.assertEqual(next(iterator)["type"], "progress")
        with self.assertRaises(TimeoutError):
            next(iterator)

    def test_lmstudio_schema_model_and_usage(self):
        captured = []
        def transport(request, timeout):
            captured.append((request.full_url, json.loads(request.data)))
            return io.BytesIO(json.dumps({"choices": [{"finish_reason": "stop", "message": {
                "content": json.dumps({"source_ids": ["B1"]})}}], "model": "test-chat",
                "usage": {"prompt_tokens": 120, "completion_tokens": 12}}).encode())
        with patch("lmstudio.urllib.request.urlopen", side_effect=transport):
            result = ask_model("Agent B", CASE["question"], CASE["agent_b"], select=True, model="test-chat")
        url, payload = captured[0]
        self.assertTrue(url.endswith("/v1/chat/completions"))
        self.assertEqual(payload["model"], "test-chat")
        self.assertTrue(payload["response_format"]["json_schema"]["strict"])
        self.assertNotIn("format", payload)
        self.assertNotIn("options", payload)
        self.assertEqual(payload["max_tokens"], 400)
        self.assertEqual(payload["reasoning_effort"], "none")
        self.assertEqual((result["prompt_tokens"], result["output_tokens"]), (120, 12))

    def test_missing_usage_remains_unknown(self):
        body = {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps({
            "answer_days": "30", "explanation": "Test", "citations": ["A1"]})}}]}
        with patch("agents.request_json", return_value=body):
            result = ask_model("Agent A", CASE["question"], CASE["agent_a"])
        self.assertIsNone(result["prompt_tokens"])
        self.assertIsNone(result["output_tokens"])

    def test_bad_finish_or_missing_choices_is_rejected(self):
        for body in ({"choices": []}, {"choices": [{"finish_reason": "tool_calls"}]}):
            with self.subTest(body=body), patch("agents.request_json", return_value=body):
                with self.assertRaises(ValueError):
                    ask_model("Agent A", CASE["question"], CASE["agent_a"])

    def test_model_list_uses_lmstudio_ids(self):
        with patch("lmstudio.request_json", return_value={"data": [{"id": "chat-b"}, {"id": "chat-a"}, {"id": "chat-b"}]}):
            self.assertEqual(lmstudio.available_models(), ["chat-a", "chat-b"])

    def test_auth_header_and_error(self):
        captured = []
        def unauthorized(request, timeout):
            captured.append(request.get_header("Authorization"))
            raise urllib.error.HTTPError(request.full_url, 401, "Unauthorized", {}, None)
        with patch.dict("os.environ", {"LM_STUDIO_API_KEY": "test-only-token"}), patch(
                "lmstudio.urllib.request.urlopen", side_effect=unauthorized):
            with self.assertRaisesRegex(RuntimeError, "authentication"):
                lmstudio.available_models()
        self.assertEqual(captured, ["Bearer test-only-token"])


class StartupChecks(unittest.TestCase):
    """Controlled CLI/API responses; these tests never start or load a real model."""

    def setUp(self):
        self.downloaded = [{"type": "llm", "modelKey": "qwen/qwen3-4b", "format": "gguf",
                            "quantization": {"name": "Q4_K_M"}}]
        self.loaded = []
        self.ready_model = {**self.downloaded[0], "identifier": "qwen/qwen3-4b",
                            "contextLength": 4096, "parallel": 1, "status": "idle"}

        def cli(cli_path, *args):
            if args == ("ls", "--json"):
                return json.dumps(self.downloaded)
            if args == ("ps", "--json"):
                return json.dumps(self.loaded)
            if args[0] == "load":
                self.loaded.append(dict(self.ready_model))
            if args[0] == "unload":
                self.loaded[:] = [m for m in self.loaded if m["identifier"] != args[1]]
            return "OK"

        self.patches = [patch("start.find_cli", return_value="lms.exe"),
                        patch("start.cli_command", side_effect=cli),
                        patch("start.available_models", return_value=["qwen/qwen3-4b"]),
                        patch("start.MODEL", "qwen/qwen3-4b"),
                        patch("start.BASE_URL", "http://127.0.0.1:1234/v1"), patch("builtins.print")]
        self.find, self.cli, self.api, *_ = [p.start() for p in self.patches]
        for p in self.patches:
            self.addCleanup(p.stop)

    def commands(self, name):
        return [c.args for c in self.cli.call_args_list if c.args[1] == name]

    def test_cold_start_loads_requested_settings_and_starts_local_server(self):
        start.prepare_lmstudio()
        self.assertEqual(self.commands("load"), [("lms.exe", "load", "qwen/qwen3-4b",
            "--identifier", "qwen/qwen3-4b", "--context-length", "4096", "--parallel", "1", "--yes")])
        self.assertEqual(self.commands("server"), [("lms.exe", "server", "start", "--port", "1234",
                                                   "--bind", "127.0.0.1")])
        self.api.assert_called_once_with()

    def test_repeat_start_reuses_correctly_loaded_model(self):
        self.loaded.append(dict(self.ready_model))
        start.prepare_lmstudio()
        self.assertFalse(self.commands("load") or self.commands("unload"))

    def test_wrong_context_reloads_only_selected_idle_model(self):
        self.loaded.extend([{**self.ready_model, "contextLength": 8192},
                            {"identifier": "another-model"}])
        start.prepare_lmstudio()
        self.assertEqual(self.commands("unload"), [("lms.exe", "unload", "qwen/qwen3-4b")])
        self.assertIn({"identifier": "another-model"}, self.loaded)

    def test_busy_model_is_not_unloaded_to_change_settings(self):
        self.loaded.append({**self.ready_model, "contextLength": 8192, "status": "predicting"})
        with self.assertRaisesRegex(RuntimeError, "busy"):
            start.prepare_lmstudio()
        self.assertFalse(self.commands("unload"))

    def test_missing_or_wrong_quantisation_does_not_substitute_a_model(self):
        for models in ([], [{**self.downloaded[0], "quantization": {"name": "Q8_0"}}]):
            with self.subTest(models=models):
                self.downloaded = models
                with self.assertRaises(RuntimeError):
                    start.prepare_lmstudio()
        self.assertFalse(self.commands("load"))
        self.api.assert_not_called()

    def test_occupied_identifier_does_not_unload_another_model(self):
        self.loaded.append({**self.ready_model, "modelKey": "different-model"})
        with self.assertRaisesRegex(RuntimeError, "different model"):
            start.prepare_lmstudio()
        self.assertFalse(self.commands("unload"))

    def test_load_settings_are_checked_after_cli_success(self):
        self.ready_model["parallel"] = 2
        with self.assertRaisesRegex(RuntimeError, "did not load"):
            start.prepare_lmstudio()
        self.api.assert_not_called()

    def test_remote_url_does_not_start_a_local_runtime(self):
        with patch("start.BASE_URL", "http://192.0.2.1:1234/v1"):
            with self.assertRaisesRegex(RuntimeError, "remote server"):
                start.prepare_lmstudio()
        self.find.assert_not_called()

    def test_api_must_expose_loaded_model_on_configured_port(self):
        self.api.return_value = []
        with patch("start.BASE_URL", "http://localhost:4321/v1"):
            with self.assertRaisesRegex(RuntimeError, "not visible"):
                start.prepare_lmstudio()
        self.assertEqual(self.commands("server")[0][-4:], ("--port", "4321", "--bind", "127.0.0.1"))

    def test_explicit_other_model_is_not_forced_to_qwen_quantisation(self):
        self.downloaded = [{"type": "llm", "modelKey": "org/other-chat", "format": "gguf",
                            "quantization": {"name": "Q8_0"}}]
        self.ready_model.update(modelKey="org/other-chat", identifier="org/other-chat",
                                quantization={"name": "Q8_0"})
        self.api.return_value = ["org/other-chat"]
        with patch("start.MODEL", "org/other-chat"):
            start.prepare_lmstudio()
        self.assertEqual(self.commands("load")[0][2], "org/other-chat")


if __name__ == "__main__":
    unittest.main(verbosity=2)
