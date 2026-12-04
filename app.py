"""A small local web server, run with: py -X utf8 app.py"""
import json
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading
import webbrowser

from agents import run_case
from lmstudio import MODEL, available_models, experiment_metadata

ROOT = Path(__file__).resolve().parent
CASES = json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))
RUN_LOCK = threading.Lock()


class Handler(BaseHTTPRequestHandler):
    def send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/api/cases":
            return self.send_json(CASES)
        if self.path == "/api/status":
            try:
                models = available_models()
                return self.send_json({"ready": bool(models), "models": models, "default_model": MODEL,
                                       "message": "LM Studio connected" if models else "Load a chat model in LM Studio"})
            except Exception as exc:
                return self.send_json({"ready": False, "models": [], "message": str(exc)})
        if self.path in ("/", "/index.html"):
            body = (ROOT / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            return self.wfile.write(body)
        self.send_error(404)

    def do_POST(self):
        if self.path != "/api/run":
            return self.send_error(404)
        # A browser on another site cannot start this local experiment
        if self.headers.get("Origin") not in (None, "http://127.0.0.1:8765", "http://localhost:8765"):
            return self.send_json({"error": "Use the local demo page"}, 403)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 1024:
                raise ValueError("Invalid request size")
            requested = json.loads(self.rfile.read(length))
            if not isinstance(requested, dict):
                raise ValueError("Invalid request")
            case = next(c for c in CASES if c["id"] == requested["case_id"])
            model = requested["model"]
            if not isinstance(model, str) or not model.strip() or len(model) > 300:
                raise ValueError("Choose a model")
        except (ValueError, KeyError, StopIteration):
            return self.send_json({"error": "Choose a valid case and chat model"}, 400)
        if not RUN_LOCK.acquire(blocking=False):
            return self.send_json({"error": "A run is already active, wait for it to finish"}, 409)

        events = []
        result = {"case_id": case["id"], "model": model, "backend": "LM Studio",
                  "started_utc": datetime.now(timezone.utc).isoformat(), "events": events,
                  "mode": "live", "status": "incomplete", "case": case}
        try:
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()

            def emit(event):
                events.append(event)
                self.wfile.write((json.dumps(event, ensure_ascii=False) + "\n").encode("utf-8"))
                self.wfile.flush()

            try:
                if model not in available_models():
                    raise ValueError("The selected model is no longer available; check the connection again")
                metadata = experiment_metadata(model)
                result.update(metadata)
                emit({"type": "metadata", **metadata})
                for event in run_case(case, model=model):
                    emit(event)
                # Read expected answers only after all model calls have finished
                key = json.loads((ROOT / "answer_key.json").read_text(encoding="utf-8"))[case["id"]]
                emit({"type": "complete", "expected": key})
                result["status"] = "complete"
            except Exception as exc:
                result["status"] = "error"
                try:
                    emit({"type": "error", "message": f"{type(exc).__name__}: {exc}. No automatic retry or replacement answer."})
                except (BrokenPipeError, ConnectionResetError):
                    pass
        finally:
            try:
                folder = ROOT / "runs"
                folder.mkdir(exist_ok=True)
                name = datetime.now().strftime("%Y%m%d_%H%M%S_%f") + "_" + case["id"] + ".json"
                (folder / name).write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
                print("Saved:", folder / name, flush=True)
            finally:
                RUN_LOCK.release()


if __name__ == "__main__":
    try:
        server = ThreadingHTTPServer(("127.0.0.1", 8765), Handler)
    except OSError as exc:
        raise SystemExit(f"Cannot open port 8765: {exc}. Close any previous demo window in the terminal.")
    print("Open http://127.0.0.1:8765 · Keep this terminal open · Ctrl+C to stop", flush=True)
    threading.Timer(0.7, lambda: webbrowser.open("http://127.0.0.1:8765")).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
