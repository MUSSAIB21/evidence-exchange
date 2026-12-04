"""Small isolation and transport checks, use controlled responses, not a real LLM."""
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import urllib.error
import lmstudio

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


if __name__ == "__main__":
    unittest.main(verbosity=2)
