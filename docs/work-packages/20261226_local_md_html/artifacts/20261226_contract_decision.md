# Contract decision for browser Markdown

Starting revision `ef5fa09bcb5f9050331274dc59f9f7b14ed88259`. Intentional behavior change approved 2026-12-26 by the operator requesting implementation of local comrak-wasm conversion, page attribution and locally executable verification. Cross-platform testing and deployment are outside this package.

Amend [Utilities](../../../ui-docs/contracts/interfaces-utilities.md#md-to-html) including processing notice and acceptance. Preserve [page availability and presentation](../../../ui-docs/controller-contract.md#page-availability) and [CSRF](../../../schemas/weppcloud-csrf-contract.md). Remove the document POST from the page so the server never gets its contents, including on runtime failure. Keep the existing bounded POST for direct clients, clipboard image semantics, current styling and shared session behavior. No model, project data or authentication changes.

High security impact for browser rendering. Exercise fresh and empty input, populated Unicode and markup, hostile HTML and image URLs, byte limits, missing assets, edits and denied clipboard. Inspect actual output offline and monitor requests on the mounted page. Existing direct endpoint tests cover compatibility.

## Independent reviews and disposition

2026-12-26 17:00 UTC. Read-only reviewer contract_correctness passed. Adopted both low suggestions for a separate citation tab and persistent load error. Read-only reviewer contract_security passed. Adopted online and offline network observation with remote and relative image checks, plus a pinned dependency advisory review. Neither found medium or high issues.
