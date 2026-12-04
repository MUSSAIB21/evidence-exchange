# Validation — LM Studio migration, 3 December 2026

## Verified in the development environment

- Eleven unit checks for prompt isolation, verbatim passage transfer, empty selections, invalid citations, truncation, visible failures, LM Studio request schema/model selection, usage accounting, model discovery and authentication handling.
- Three HTTP integration tests, including all three cases and twelve controlled generation requests, metadata streaming, saved JSON records, missing models, server errors, malformed requests and cross-origin rejection.
- JavaScript syntax and DOM-test-double checks for model selection, three-case preview navigation, streamed results, saved-report metadata/reopening, case switching and error display. These checks do not verify actual browser rendering.

The integration server returns controlled test responses. They are not model outputs and are not bundled as experimental results.

## Still to verify on the target machine

- The remaining `standard_after` case with a real model, and analysis of the observed date error below.
- Startup and runtime behaviour on the university PCs, including memory use and GPU compatibility.
- Real-browser appearance and interaction on the target display.

The server's model list indicates visibility, not proof that a model is loaded or capable of structured chat. Context length and GPU offload are configured separately in LM Studio. Optional machine metadata is user-entered and explicitly labelled unverified.

No real model benchmark or public-dataset evaluation was performed for this migration. PREVIEW.html remains an explicitly labelled illustration.

## Real API smoke test, 4 December 2026

- Verified original Qwen3-4B, API ID `qwen/qwen3-4b`, using `lmstudio-community/Qwen3-4B-GGUF/Qwen3-4B-Q4_K_M.gguf` with Q4_K_M quantisation.
- LM Studio 0.4.29+2; selected Vulkan llama.cpp runtime 2.86.0; loaded context 4096 and parallelism 1.
- The client explicitly sends `reasoning_effort: "none"` on every Chat Completions request. This endpoint rejects `"off"`. No inference setting was inferred from the chat interface.
- All four real calls for `priority_after` returned valid JSON, `finish_reason: "stop"`, empty reasoning content and zero reported reasoning tokens with temperature 0, seed 7 and maximum output 400 tokens.
- Actual outputs: A alone 30; B selected B1; A with evidence 60; full-information control 60. The incorrect local-only answer remains in the record.
- Two separate 128-token arithmetic probes contrasted `"none"` (zero reasoning tokens, complete answer) with `"low"` (126 reasoning tokens, truncated, empty answer). The truncated diagnostic was retained. Total: six generations and two rejected HTTP requests.
- Raw requests/responses and artifact/load metadata are saved locally under `runs/qwen3_api_verification_20261204/`, which is ignored by Git.

The 14 inference/client and HTTP checks passed at this stage. This smoke test does not establish benchmark accuracy or equivalent behaviour on other models or runtime versions.

## Windows startup and real HTTP check, 4 December 2026

- `py -m unittest checks server_checks -v` passes all **24 controlled-response checks**, including ten new startup checks. These cover model reuse, requested load settings, missing/wrong models, busy models, occupied identifiers, custom models/ports and remote-server handling.
- The actual batch file prepared LM Studio successfully with the API server stopped and the model unloaded, and reused the model on a subsequent start. It confirmed Qwen3-4B Q4_K_M, context 4096 and parallelism 1.
- Normal `START_WINDOWS.bat` execution launched the application and opened the browser. The page, cases and status endpoints were served successfully. Visual layout has not been reviewed.
- A real `priority_before` comparison through the launched HTTP server completed all four calls with valid JSON: A alone 30; B selected B1; A with evidence **60**; full-information control **60**. The reference is **30**, because 15 June precedes the amendment's 1 July effective date. Both final answers are therefore model errors despite successful evidence delivery and JSON parsing.
- These four additional generations used the existing prompts and explicit non-thinking API settings. No retries, repaired responses or replacement answers were used. The streamed results and application run log remain local in `runs/`, including `runs/launcher_verification_20261204/priority_before_http.json`.

Startup success does not establish answer accuracy. The observed date error needs investigation before larger experiments.
