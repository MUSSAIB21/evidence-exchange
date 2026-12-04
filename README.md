# Evidence Exchange

This is an early prototype for my final-year project. I'm looking at how AI agents share information when they have access to different documents.

The demo uses a simple contract example. One agent has the original agreement, while another has an amendment and a billing update. I compare the answer before and after evidence is shared, then compare both with one agent that can see all the documents.

## What the demo does

There are three cases involving a fictional customer called Northstar:

- A Priority customer after an amendment takes effect
- A Priority customer before the amendment takes effect
- A Standard customer who is not covered by the amendment

The original notice period is 30 days. The amendment changes it to 60 days for Priority customers from 1 July 2026. These examples check whether the model pays attention to the date and customer type.

The comparison has three conditions:

| Condition | Documents available |
|---|---|
| A answers alone | Original agreement |
| A answers with B's evidence | Original agreement plus the passages B selects |
| One agent with everything | All documents |

The same model is used for both agents, with separate prompts. B selects source IDs and Python copies the original passages to A. A's second answer starts fresh and does not receive its first answer.

There are four model calls in total because selecting B's evidence needs its own call.

## Running it

You need Python 3.10 or newer and LM Studio. There are no extra Python packages to install.

1. Download or clone this repository and extract it if needed.
2. Once per PC, open LM Studio and download the original **Qwen3-4B Q4_K_M GGUF**: repository `lmstudio-community/Qwen3-4B-GGUF`, file `Qwen3-4B-Q4_K_M.gguf`. You can also import a copy of this file. This is the original Qwen3-4B, not the Instruct-2507 model.
3. Double-click **`START_WINDOWS.bat`**. It starts LM Studio's local runtime, loads the model with a 4096-token context and parallelism 1, starts the API server, and opens the demo.
4. Click **Run comparison**. The prepared model is selected automatically.

The launcher checks the downloaded quantisation and loaded settings. It reuses a correctly loaded model and reloads the selected idle model if its context or parallelism differs. Other models are left loaded. A missing model or failed command produces a visible error; the launcher does not download a substitute or generate sample answers. Startup makes no inference calls.

The launcher was developed with LM Studio 0.4.29+2 and its `lms` CLI. It normally finds the CLI under your user folder at `.lmstudio/bin/lms.exe`, or on `PATH`. If needed, set `LM_STUDIO_CLI` to its full path. Python and LM Studio still need to be installed on each PC; no Python packages are required.

To prepare LM Studio without opening the demo:

```powershell
py -X utf8 start.py --prepare-only
```

For a manually managed server, you can still start the application directly:

```powershell
py -X utf8 app.py
```

Keep the demo terminal and LM Studio runtime running during a comparison. Closing the demo does not unload the model or stop LM Studio's server. On Linux or macOS, configure LM Studio manually and use `python3 app.py`.

The default LM Studio address is `http://127.0.0.1:1234/v1`. If you use another local port, set `LM_STUDIO_BASE_URL` before starting Python. For remote servers, start `app.py` directly; the launcher only manages local HTTP servers. If your server requires authentication, set `LM_STUDIO_API_KEY` locally. The program reads environment variables, not a `.env` file.

The default model identifier is `qwen/qwen3-4b`. You can set `LM_STUDIO_MODEL` to another downloaded model key shown by `lms ls --json`; it must support the required structured responses. Every inference request explicitly sends temperature 0, seed 7, maximum output 400 tokens and `reasoning_effort: "none"`. These API settings do not depend on LM Studio's chat interface. Other model/runtime combinations need their own inference check.

Choose a chat model rather than an embedding model. A model appearing in the list does not always mean it is loaded. GPU settings are managed in LM Studio; the Python code is the same on AMD, NVIDIA and CPU setups.

## Looking at the results

The **Case files** tab shows the documents each agent receives. The **Comparison** tab shows the answers and citations. You can expand **Evidence sent by B** to see exactly what was shared.

Runs are saved as JSON in `runs/`. You can also download the data or save an HTML report from the page.

`PREVIEW.html` is only an illustration with handwritten sample answers. It does not run a model.

Optional hardware and model settings can be recorded using `machine.example.json`.

## Main files

| File | What it does |
|---|---|
| `agents.py` | Builds the prompts and runs the four calls |
| `lmstudio.py` | Connects to LM Studio and lists models |
| `start.py`, `START_WINDOWS.bat` | Prepare local LM Studio and start the application |
| `app.py` | Runs the local server and saves results |
| `index.html` | Contains the interface |
| `cases.json` | Holds the fictional examples |
| `answer_key.json` | Holds reference answers, checked after the model calls |
| `checks.py`, `server_checks.py` | Test the code using controlled responses |

To run the checks:

```powershell
py -m unittest checks server_checks -v
```

See [VALIDATION.md](VALIDATION.md) for what has been checked and what still needs testing with a real model.

## Current limits and next steps

This is a small demonstration, not a finished research evaluation. The examples are fictional and closely related. Sharing evidence uses more model calls than the single-agent conditions, so the results cannot establish that multiple agents are better.

Checking a citation only confirms that the agent could see that source. It does not prove the explanation is correct. The reference comparison checks the answer string. Failures remain visible rather than being replaced with a correct answer.

The next step is to test actual model runs, examine the mistakes and choose a larger evaluation set. RAG, persistent memory and a third agent have not been added yet.

Some of the background reading is [PAKTON](https://aclanthology.org/2025.emnlp-main.403/), [Lost in the Middle](https://aclanthology.org/2024.tacl-1.9/) and [LLM Agents for Coordinating Multi-User Information Gathering](https://aclanthology.org/2025.findings-acl.916/). This prototype is not a reproduction of those systems.
