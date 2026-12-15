# Deval report invalidation
> Locally verified on 2026-12-15 UTC. No production rollout.

Restore fresh Deval in the Details results on first open after a rerun.
The [render contract](../../schemas/weppcloudr-render-execution-contract.md#deval-cache-freshness)
governs the queued report. Keep the R template, job graph, identities, access
controls and manual refresh unchanged. Security impact is low. Cache checks
use fixed paths under the authorized active root and existing artifact controls.
No new endpoint or execution authority is involved. See the [tracker](tracker.md).
