"""Prepare local LM Studio, then start the demo. No extra Python packages needed."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.parse import urlsplit

from lmstudio import BASE_URL, MODEL, available_models

ROOT = Path(__file__).resolve().parent
CONTEXT_LENGTH = 4096
DEFAULT_MODEL = "qwen/qwen3-4b"
MODEL_FILE = "Qwen3-4B-Q4_K_M.gguf"


def find_cli():
    override = os.environ.get("LM_STUDIO_CLI")
    candidates = [override] if override else [
        str(Path.home() / ".lmstudio" / "bin" / "lms.exe"), shutil.which("lms")]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return str(candidate)
    raise RuntimeError("Cannot find LM Studio's lms CLI. Open LM Studio once, or set "
                       "LM_STUDIO_CLI to the full path of lms.exe.")


def cli_command(cli, *args):
    """Use argument lists, without a shell or extra terminal windows."""
    result = subprocess.run(
        [cli, *args], capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=300, creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
    if result.returncode:
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(f"LM Studio command failed: lms {' '.join(args)}\n{detail}")
    return result.stdout


def cli_models(cli, command):
    result = json.loads(cli_command(cli, command, "--json"))
    if not isinstance(result, list) or any(not isinstance(m, dict) for m in result):
        raise RuntimeError("LM Studio returned an unexpected model list. "
                           "Use LM Studio 0.4.29 or a compatible version.")
    return result


def quantisation(model):
    return (model.get("quantization") or {}).get("name")


def check_loaded(model, model_key):
    if model.get("modelKey") != model_key:
        raise RuntimeError(f"The API identifier {MODEL} belongs to a different model. "
                           "Unload that instance in LM Studio before starting the demo.")
    if MODEL == DEFAULT_MODEL and quantisation(model) != "Q4_K_M":
        raise RuntimeError("The loaded Qwen3-4B is not Q4_K_M. Select the Q4_K_M version "
                           "in LM Studio before starting the demo.")
    return model.get("contextLength") == CONTEXT_LENGTH and model.get("parallel") == 1


def prepare_lmstudio():
    address = urlsplit(BASE_URL)
    if (address.scheme != "http" or address.hostname not in ("127.0.0.1", "localhost")
            or address.path.rstrip("/") != "/v1" or address.username or address.password
            or address.query or address.fragment):
        raise RuntimeError("Automatic startup needs a local http://127.0.0.1:PORT/v1 address. "
                           "For a manually managed or remote server, run py -X utf8 app.py.")
    port = address.port or 80
    cli = find_cli()
    print("Starting LM Studio...", flush=True)
    cli_command(cli, "daemon", "up")
    downloaded = cli_models(cli, "ls")
    matches = [m for m in downloaded if m.get("type") == "llm" and (
        m.get("modelKey") == MODEL or
        (MODEL == DEFAULT_MODEL and str(m.get("path", "")).replace("\\", "/")
         .casefold().endswith("/" + MODEL_FILE.casefold())))]
    if len(matches) != 1:
        hint = (f"Download lmstudio-community/Qwen3-4B-GGUF, file {MODEL_FILE}, in LM Studio "
                "once on this PC. You can also import a copy of that GGUF file."
                if MODEL == DEFAULT_MODEL else f"Download {MODEL} in LM Studio on this PC.")
        raise RuntimeError(f"Cannot identify one downloaded chat model for {MODEL}.\n{hint}")
    selected = matches[0]
    if MODEL == DEFAULT_MODEL and (selected.get("format") != "gguf"
                                   or quantisation(selected) != "Q4_K_M"):
        raise RuntimeError("Automatic startup expects the original Qwen3-4B Q4_K_M GGUF. "
                           "Select its Q4_K_M variant in LM Studio first.")
    key = selected["modelKey"]
    loaded = next((m for m in cli_models(cli, "ps") if m.get("identifier") == MODEL), None)
    configured = loaded is not None and check_loaded(loaded, key)
    if loaded is not None and not configured:
        if loaded.get("status") != "idle":
            raise RuntimeError("The model is busy. Wait for its current work to finish, then start again.")
        print("Reloading the selected model with context 4096 and parallelism 1...", flush=True)
        cli_command(cli, "unload", MODEL)
    if not configured:
        print(f"Loading {MODEL}; this can take a minute...", flush=True)
        cli_command(cli, "load", key, "--identifier", MODEL, "--context-length",
                    str(CONTEXT_LENGTH), "--parallel", "1", "--yes")
        loaded = next((m for m in cli_models(cli, "ps") if m.get("identifier") == MODEL), None)
        if loaded is None or not check_loaded(loaded, key):
            raise RuntimeError("LM Studio did not load the requested context 4096 and parallelism 1.")
    cli_command(cli, "server", "start", "--port", str(port), "--bind", "127.0.0.1")
    if MODEL not in available_models():
        raise RuntimeError("The loaded model is not visible through the configured API. "
                           "Check LM_STUDIO_BASE_URL and any required LM_STUDIO_API_KEY.")
    print(f"Ready: {MODEL} | {quantisation(loaded) or 'quantisation not reported'} | "
          "context 4096 | parallelism 1", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare-only", action="store_true",
                        help="prepare and check LM Studio without opening the demo")
    args = parser.parse_args()
    try:
        if sys.version_info < (3, 10):
            raise RuntimeError("Python 3.10 or newer is required.")
        prepare_lmstudio()
        if not args.prepare_only:
            return subprocess.call([sys.executable, "-X", "utf8", str(ROOT / "app.py")], cwd=ROOT)
        return 0
    except (RuntimeError, OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"\nStartup stopped: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
