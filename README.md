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
2. Open LM Studio and load a chat model. Qwen2.5-3B-Instruct in a 4-bit GGUF version is the starting suggestion for a machine with limited memory.
3. Set the context length in LM Studio to 4096 to start with, if memory allows.
4. Start the local server from LM Studio's Developer tab.
5. Double-click `START_WINDOWS.bat`.
6. Open `http://127.0.0.1:8765`, choose your model and click **Run comparison**.

You can also start it from the project folder:

```powershell
py -X utf8 app.py
```

Keep LM Studio and the terminal open during a run. On Linux or macOS, use `python3 app.py`.

The default LM Studio address is `http://127.0.0.1:1234/v1`. If you use another port, set `LM_STUDIO_BASE_URL` before starting Python. If your server requires authentication, set `LM_STUDIO_API_KEY` locally. The program reads environment variables, not a `.env` file.

Choose a chat model rather than an embedding model. A model appearing in the list does not always mean it is loaded. GPU settings are managed in LM Studio; the Python code is the same on AMD, NVIDIA and CPU setups.

## Looking at the results

The **Case files** tab shows the documents each agent receives. The **Comparison** tab shows the answers and citations. You can expand **Evidence sent by B** to see exactly what was shared.

Runs are saved as JSON in `runs/`. You can also download the data or save an HTML report from the page.

`PREVIEW.html` is only an illustration with handwritten sample answers. It does not run a model.

### Do I need machine.json?

No. `machine.example.json` is just a template for recording which computer, model file and LM Studio settings were used.

You can leave it alone for normal demos. Without `machine.json`, the app still runs and saves answers, timings, token counts when available, and generation settings. It simply has no extra hardware notes.

For later experiments across different computers, copy the template to `machine.json` and fill it in. It records settings; it does not change them. That file is excluded from Git.

## Main files

| File | What it does |
|---|---|
| `agents.py` | Builds the prompts and runs the four calls |
| `lmstudio.py` | Connects to LM Studio and lists models |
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
