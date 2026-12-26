# Security review of local Markdown rendering

Independent reviewer contract_security, 2026-12-26 17:07 UTC. High impact for a public Markdown renderer. Reviewed `ce2cfc6ce..43f19f4d0` against [Utilities](../../../ui-docs/contracts/interfaces-utilities.md#md-to-html), including generated assets, browser tests and the [dependency audit](dependency.md). Confirmed checkpoint ancestry.

## Findings and disposition

Pass for local implementation. Zero unresolved high, medium or low findings. Reviewed loader and binary hashes across installation, build and static directories. The loader requests the adjacent binary. Document text enters WebAssembly as a string with fixed safe options. No document path to the three serde_json findings was identified.

The editor has no submitting form or server fallback. The preview removes images before insertion and Comrak suppresses raw HTML. Attribution isolates opener and referrer. Copying deliberately puts the result on the clipboard. Other applications can fetch image references after paste. The existing API keeps CSRF, request limits and cache controls. Session heartbeat is separate from document conversion.

[Browser and API evidence](../tracker.md#local-validation) covers both valid and hostile states in the [correctness review](20261226_correctness_review.md). Large inputs can occupy the main thread during synchronous rendering. The 1 MiB checks limit accepted input and output, without bounding peak memory. No production, external editor or cross-platform qualification claimed.
