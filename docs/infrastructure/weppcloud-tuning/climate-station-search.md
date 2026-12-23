# Duplicate Climate station searches

## Finding

A saved station caused the run page to request the ranking again after the Climate controller had already started it. The controller ignored the older response, but Flask still handled both searches. Repeating page initialization added another search.

The [December 22 production sample](20261222-flask-sample.csv) contained six successful heuristic searches with a median browser duration of 21.07 seconds. The aggregate has no per-request timestamps. It cannot establish three searches on one page or explain a specific 502.

## Forest verification on December 23, 2026 UTC

Chromium ran the rendered Climate form, run bootstrap and controller bundle with a saved station and simulated responses. The ranking response was delayed by 120 ms. Counts are per page. The baseline used the controller from `58b470dfd`.

| Page startup | Searches before | Searches after | Monthly summaries before | Monthly summaries after |
| --- | ---: | ---: | ---: | ---: |
| Normal | 2 | 1 | 3 | 2 |
| Bootstrap called twice | 3 | 1 | 4 | 2 |

The singleton owns the initial search. Bootstrap still restores job and report state. This restores [idempotent initialization](../../ui-docs/controller-contract.md#singleton--bootstrap) for distance, multi-factor, EU and AU ranking. Explicit refreshes remain available. The first summary can display the current station while ranking runs. The second reads the result because a [first search can select a station](../../ui-docs/contracts/climate-station-ranking-contract.md#selection-on-refresh).

## Rollout check

On a disposable project with a saved station, open the browser network panel and reload with Multi-factor ranking selected. Expect one `view/heuristic_stations/` GET and the saved station still selected. Switch to Distance ranking and back. Expect one search per change. Auto should send no ranking GET. Record the release and observed counts separately from recorder traffic. If station loading regresses, revert the Climate change alone and rebuild the controller bundle through the normal release process.
