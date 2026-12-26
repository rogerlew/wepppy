# Correctness and user experience review

Codex, December 23, 2026 UTC, perf/wepp1-recorder-opt-in. Reviewed the Climate singleton against [page-local reuse](../../../ui-docs/contracts/climate-station-ranking-contract.md#page-local-reuse) and the [contract decision](20261222_contract_decision.md) at f71ef3d1b, after base 2a5efaac5.

## State and action coverage

| State | Expected result | Evidence |
| --- | --- | --- |
| First load or reload | Fresh lookup with server selection | Chromium with the generated bundle |
| Empty ranking or only a saved station | Preserve the choice and retry next time | Climate Jest empty and unconfirmed cases |
| Valid list with explicit choice, including off-list | Switching back displays the saved choice with no GET | Browser method switches and Jest off-list case |
| Implicit, unavailable or disabled choice | No reuse | Jest unconfirmed cases and Flask route tests for catalog selection |
| Request failure or edit in progress | Show the current error, allow retry, wait for the station save before reading its new list | Jest rejection and deferred save cases |
| Invalidated pending search | Old success or failure cannot replace the new entry | Jest dataset replacement races |

## Results and limits

The first regression run failed seven cases. A further test reproduced restored job events canceling the first lookup. The controller now distinguishes the saved outlet display and old polled completions from new changes. Local job completions clear both kinds of list. The regression exercises the controller with actual DOM options. Existing route tests cover persisted selection, escaped markup and unavailable stations. No safety, model, persistence or execution boundary changed.

On Forest, Chromium consumed the rebuilt controllers-gl.js with rendered Climate markup and run initialization. The initial lookup plus eight ranking changes issued four GETs and eight mode POSTs, preserving the saved option. A new selection, watershed event and reload produced fresh reads. Repeated bootstrap still sent one ranking GET. Transport responses were simulated, including regional options in the test catalog. See the [tuning record](../../../infrastructure/weppcloud-tuning/climate-station-search.md#reuse-when-switching-ranking-methods) for field verification. No unresolved medium or high findings. No production latency claim.
