# WEPPcloud production tuning

Track one change at a time on wepp1. Record the release, observation window in UTC, traffic mix, measured effects and rollback decision. Keep browser timing separate from server processing time. See the [deployment and tuning knowledgebase](../deployment-tuning-knowledgebase.md) for the wider stack.

| Change | Status | Primary check |
| --- | --- | --- |
| [Disable automatic project recording](recorder.md) | Candidate, awaiting rollout | Ordinary project loads and polls produce zero recorder POSTs from refreshed clients. |
| [Remove duplicate station searches](climate-station-search.md) | Verified on Forest, awaiting rollout | Reloading a project in a ranked mode sends one station search. |
| [Reuse station lists in the current tab](climate-station-search.md#reuse-when-switching-ranking-methods) | Verified on Forest, awaiting rollout | Switching back to a method with a valid list skips its ranking GET. |
| [Speed up station searches](station-search-performance.md) | Forest tests, awaiting rollout | Compare first and repeat requests separately. Confirm the saved station with and without terrain. |
| [Keep map coordinates and station elevations local](station-search-performance.md#operations) | Forest tests, awaiting rollout | Hover generates no project traffic. Check for orphan containers. |

## Comparing releases

Use comparable project sizes, active jobs and observation periods. Record request counts by upstream and route, response status, latency distribution and worker restarts. Include the number of observations. Report missing measurements explicitly. Keep credentials, request bodies, raw query strings and account identifiers out of this directory.

Keep follow-up experiments separate. The December incident also showed paired climate station requests and intermittent proxy errors. Changing multiple settings together would make their effects harder to interpret.
