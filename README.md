# Evidence Exchange

A small local experiment about how language-model agents share contractual evidence. The interface compares an answer from the original agreement, an answer after another agent selects evidence, and a single-agent answer with every document available.

The demo uses **LM Studio**, **Python's standard library**, and **HTML/CSS/JavaScript**. It contains three fictional examples, not a public legal benchmark. No training or paid API is required.

## Quick start on Windows

1. Install Python 3.10 or newer if needed: https://www.python.org/downloads/windows/
2. Open LM Studio. Download a small **chat/instruct GGUF model**, such as Qwen2.5-3B-Instruct in a 4-bit quantization, if it is not already available. Keep the same model file for comparable experiments.
3. Load the model. Start with a **4,096-token context** for these short examples. Context length and GPU offload are set in LM Studio, not by this application. Reduce memory demand if your computer cannot accommodate that configuration.
4. Start LM Studio's local server from its **Developer** tab. The default address used here is `http://127.0.0.1:1234/v1`.
5. Download and extract this project, or clone the repository. Double-click **START_WINDOWS.bat**.
6. Open `http://127.0.0.1:8765` if the browser does not open automatically. Choose your chat model in the top-right selector, select a case and press **Run comparison**.

Alternatively, open a terminal in the project folder:

```powershell
py -X utf8 app.py
```

On Linux/macOS, use `python3 app.py`. Keep the terminal and LM Studio server running while using the app. Stop the Python server with Ctrl+C.

There are no additional Python packages to install. Downloading model weights is a separate step. The model list can include downloaded but unloaded models when LM Studio's just-in-time loading is enabled; seeing a model in the selector does not prove it is already loaded or supports chat/structured output. Choose a chat model, not an embedding model.

### NVIDIA, AMD and CPU execution

The same application code works with each. Configure the appropriate LM Studio runtime and drivers on the machine: CUDA for supported NVIDIA GPUs, Vulkan or supported ROCm configurations for AMD, or CPU execution when no usable GPU is available. GPU offload depends on available memory. Do not assume all graphics cards or university installations support every runtime.

An 8 GB machine needs a small model and modest context; speed and available memory vary. The initial local run should establish feasibility before starting an experiment batch.

### Optional connection settings

Defaults work with LM Studio's usual local server. To use a different port or preferred model, set environment variables in PowerShell **before starting Python in that same terminal**:

```powershell
$env:LM_STUDIO_BASE_URL = "http://127.0.0.1:1234/v1"
$env:LM_STUDIO_MODEL = "your-exact-model-identifier"
py -X utf8 app.py
```

The model variable only sets the preferred initial selection. The interface uses the actual identifiers returned by your LM Studio server. If server authentication is enabled, also set `LM_STUDIO_API_KEY` locally. Never commit an API token. This program reads environment variables directly; it does not load `.env` files.

## The comparison

| Condition | Evidence available | Model calls |
|---|---|---:|
| A answers alone | Original agreement | 1 |
| A answers with B's evidence | Original plus passages B selects from its documents | 2 |
| One agent, all documents | Every source | 1 |

There are four sequential calls per complete comparison. The same selected model is used for every role. Each call receives a fresh message history. A's second answer does not see its first answer.

B returns source IDs. Python validates those IDs and transfers the original passages verbatim. B does not receive A's private agreement, and A receives only the selected passages in the exchange condition. The sequence is fixed; this version does not implement autonomous requests or multi-turn discussion.

The three cases use the same original 30-day notice rule, a 60-day amendment for Priority customers from 1 July 2026, and an unrelated billing update:

| Case | Full-evidence reference |
|---|---:|
| Priority customer, 15 July | 60 days |
| Priority customer, 15 June | 30 days |
| Standard customer, 15 July | 30 days |

The model can answer `INSUFFICIENT`. An agent with partial evidence may reasonably abstain; differing from the full-evidence reference does not by itself show irrational reasoning.

## Inspecting and saving a run

**Case files** shows the question and document assignments. **Comparison** shows results as calls finish. Expand **Evidence sent by B** to inspect the exact transferred text. **Run details** includes duration and token counts when the server supplies them; the exchange total includes both calls.

The server automatically saves JSON records under `runs/`, including failures. **Save report** exports a standalone HTML report and **Download data** exports JSON. All capture the selected model, LM Studio backend and generation settings. API tokens are never added to run metadata.

For formal runs, copy `machine.example.json` to `machine.json` and fill in hardware, LM Studio/runtime versions, exact model file/quantization, context length and GPU offload. These are explicitly labelled user-supplied notes, not automatically verified measurements. The local file and generated runs are ignored by Git.

`PREVIEW.html` is an offline illustration with handwritten sample answers. It is labelled as such and makes no model calls. It must not be reported as experimental output.

## Files

| File | Responsibility |
|---|---|
| `agents.py` | Role prompts, response validation and four-call sequence |
| `lmstudio.py` | Local API connection, model discovery and metadata |
| `app.py` | HTTP routes, run lock, event streaming and saved logs |
| `index.html` | Interface, model selection, result display and exports |
| `cases.json` | Fictional questions and separate source assignments |
| `answer_key.json` | Reference answers, loaded only after generation |
| `checks.py` | Unit checks using controlled responses |
| `server_checks.py` | HTTP integration checks with a mock LM Studio server |
| `machine.example.json` | Optional template for recording experiment hardware/settings |

## Checks

```powershell
py -m unittest checks server_checks -v
```

These checks need neither LM Studio nor a model. They test software behavior, not model accuracy. See [VALIDATION.md](VALIDATION.md) for what has and has not been verified.

## Experimental limits

- Generation uses temperature 0, seed 7 and a maximum of 400 output tokens. These settings do not guarantee identical outputs across hardware or runtimes.
- There are no hidden retries, response repairs or replacement answers. Invalid structures, inaccessible citations, truncation and server failures remain visible.
- Citation validation establishes source visibility, not semantic support. Matching the reference compares the answer string, not the quality of the full explanation.
- Conditions differ in evidence and computation. This demo does not prove a multi-agent advantage. Timing includes loading and uses a fixed order, so it is not a speed benchmark.
- Three related fictional examples do not establish generalization. There is no public-dataset evaluation, RAG index, vector database, persistent shared memory or third agent in this version.
- Source separation is an experimental control, not a production security boundary. This is controlled document reasoning, not a legal-advice service.

## Background

The prototype explores evidence access and communication. It is not a reproduction of the following papers:

- [PAKTON](https://aclanthology.org/2025.emnlp-main.403/) — legal question answering and evidence-gathering workflows.
- [Lost in the Middle](https://aclanthology.org/2024.tacl-1.9/) — the distinction between evidence being present and being used.
- [LLM Agents for Coordinating Multi-User Information Gathering](https://aclanthology.org/2025.findings-acl.916/) — distributed-information gathering and candidate future comparisons.

LM Studio API references: [chat completions](https://lmstudio.ai/docs/developer/openai-compat/chat-completions), [structured output](https://lmstudio.ai/docs/developer/openai-compat/structured-output), [model discovery](https://lmstudio.ai/docs/developer/openai-compat/models).

## Moving from the earlier Ollama demo

Use this complete folder rather than mixing individual files with the old version. Ollama is no longer required. The agent roles, cases and experimental sequence are preserved; the runtime connection, model selector, checks and setup instructions have changed. Old run files should retain their original runtime labels and should not be pooled with new timing measurements.
