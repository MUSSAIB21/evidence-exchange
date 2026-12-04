# Validation — LM Studio migration, 3 December 2026

## Verified in the development environment

- Eleven unit checks for prompt isolation, verbatim passage transfer, empty selections, invalid citations, truncation, visible failures, LM Studio request schema/model selection, usage accounting, model discovery and authentication handling.
- Three HTTP integration tests, including all three cases and twelve controlled generation requests, metadata streaming, saved JSON records, missing models, server errors, malformed requests and cross-origin rejection.
- JavaScript syntax and DOM-test-double checks for model selection, three-case preview navigation, streamed results, saved-report metadata/reopening, case switching and error display. These checks do not verify actual browser rendering.

The integration server returns controlled test responses. They are not model outputs and are not bundled as experimental results.

## Still to verify on the target machine

- Actual LM Studio inference and JSON-schema behavior with the downloaded chat model.
- Windows launcher execution, available RAM, compatible GPU runtime and latency.
- Real-browser appearance and interaction on the target display.

The server's model list indicates visibility, not proof that a model is loaded or capable of structured chat. Context length and GPU offload are configured separately in LM Studio. Optional machine metadata is user-entered and explicitly labelled unverified.

No real model benchmark or public-dataset evaluation was performed for this migration. PREVIEW.html remains an explicitly labelled illustration.
