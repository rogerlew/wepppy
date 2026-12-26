# Private Markdown conversion in WEPPcloud

Opened 2026-12-26 17:00 UTC. People using MD to HTML should be able to paste sensitive material after disconnecting and copy the result without submitting a document to WEPPcloud.

## Scope and acceptance

Wire the real browser page to locally served [comrak-wasm](https://github.com/jeremy-code/comrak-wasm), cite it before input and preserve both clipboard formats. Keep the existing public API, README editor and shared shell compatible. No server fallback, storage, services or deployment. The operator owns cross-platform qualification.

Follow the [Utilities contract](../../ui-docs/contracts/interfaces-utilities.md#md-to-html). Require generated asset readback, local browser evidence for offline conversion, privacy, limits and failure handling, plus independent correctness and security review. Security impact is high for public Markdown rendering. See the [tracker](tracker.md).

## Closure

Closed 2026-12-26 17:08 UTC for local implementation and verification on branch `feature/local-md-html`. [Results and scope](tracker.md#local-validation) include Linux Chromium and direct API checks. No deployment.
