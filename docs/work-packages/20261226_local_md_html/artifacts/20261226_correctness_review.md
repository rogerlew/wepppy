# Correctness and user experience

Independent reviewer contract_correctness, 2026-12-26 17:07 UTC. Pass for local implementation. Reviewed [Utilities, MD to HTML](../../../ui-docs/contracts/interfaces-utilities.md#md-to-html), the changes from checkpoint `ce2cfc6ce` through `43f19f4d0`, tests, [tracker](../tracker.md) and both captures. Confirmed ancestry. No blocking findings.

| State | Result observed |
| --- | --- |
| First visit or never used | Empty editor and preview, copying disabled. No stored project state. |
| Empty Markdown | Valid empty output after conversion. |
| Populated or edited | Offline Unicode, formatting and links rendered. Editing invalidated both outputs. |
| Compatible clients | Direct API tests retained. Clipboard preserves HTML including images and readable text. |
| Hostile or oversized | Raw HTML omitted. Image alt text displayed without requests. Separate UTF-8 input and HTML limit messages allow shorter retries. |
| Unavailable resources | Blocked WASM leaves navigation and editing available with persistent reload advice. Clipboard denial offers manual copy. |

The real page consumed the [built assets](dependency.md), with exact source comparison to Python and clipboard readback. No project persistence or model job applies. Controls preserved valid output and prevented stale copies. The reviewer identified an unforced render exception as an evidence gap. After review Codex injected a one-input throw in the served binding during a temporary browser check. Inline recovery, disabled copy, retained input and successful retry passed. This exercises error handling only. Blocking the loader and disabling JavaScript separately also preserved input with no submission.

No open medium or high findings. [Separate security review](20261226_security_review.md). Local Linux evidence only.
