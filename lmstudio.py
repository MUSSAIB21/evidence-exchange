"""Small standard-library client for LM Studio's local API."""
import json
import os
from pathlib import Path
import urllib.error
import urllib.request

BASE_URL = os.environ.get("LM_STUDIO_BASE_URL", "http://127.0.0.1:1234/v1").rstrip("/")
MODEL = os.environ.get("LM_STUDIO_MODEL", "qwen/qwen3-4b")
# Chat Completions uses "none"; the native API's "off" is rejected here.
# Send this on every call rather than relying on LM Studio's chat settings.
OPTIONS = {"temperature": 0, "seed": 7, "max_tokens": 400, "reasoning_effort": "none"}


def request_json(path, payload=None, timeout=300):
    """Read one response, without retrying or replacing failed generations."""
    headers = {"Content-Type": "application/json"}
    token = os.environ.get("LM_STUDIO_API_KEY")
    if token:
        headers["Authorization"] = "Bearer " + token
    request = urllib.request.Request(
        BASE_URL + path,
        data=None if payload is None else json.dumps(payload).encode("utf-8"),
        headers=headers,
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        if exc.code == 401:
            raise RuntimeError("LM Studio requires authentication; set LM_STUDIO_API_KEY before starting the demo") from exc
        raise RuntimeError(
            f"LM Studio returned HTTP {exc.code}; check its server log, loaded model and JSON-schema support"
        ) from exc
    except urllib.error.URLError as exc:
        raise RuntimeError("Cannot reach LM Studio; start its local server and check LM_STUDIO_BASE_URL") from exc


def available_models():
    """Visibility does not guarantee the model is loaded or supports chat."""
    result = request_json("/models", timeout=5)
    entries = result.get("data") if isinstance(result, dict) else None
    if not isinstance(entries, list):
        raise ValueError("LM Studio returned an invalid model list")
    return sorted({item["id"] for item in entries
                   if isinstance(item, dict) and isinstance(item.get("id"), str) and item["id"]})


def experiment_metadata(model):
    """Optional user-recorded load/hardware details, never a verified measurement."""
    path = Path(__file__).parent / "machine.json"
    notes = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
    return {"backend": "LM Studio", "model": model, "options": dict(OPTIONS),
            "machine_notes_user_supplied": notes,
            "load_settings": "Context length and GPU offload are configured in LM Studio, not verified by this app"}
