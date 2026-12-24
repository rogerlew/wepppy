# Delineation map recovery and Hillslope Statistics

Closed 2026-12-24 18:01 UTC. Opened 2026-12-24 16:37 UTC. WEPPcloud project users need to see the finished map without a manual reload and understand the hillslopes produced by watershed abstraction. The controller and watershed report maintainers own this work. See the [tracker](tracker.md), [ExecPlan](prompts/completed/implementation.md) and [decision](artifacts/20261224_contract_decision.md).

## Outcome

[PR #890](https://github.com/rogerlew/wepppy/pull/890) includes bounded map recovery and Hillslope Statistics. Forest validation passed on the candidate branch. See the [review and screenshot](artifacts/20261224_correctness_review.md) and the [validation record](tracker.md#validation). No production change was made.

## Evidence and scope

On 2026-12-24 wepp2 completed the subcatchment job at 15:59:47.119 UTC. At 15:59:47.217 UTC the web host raised FileNotFoundError for subcatchments.WGS.geojson. The file timestamp was 15:59:40.773 UTC. A later direct web-container read found 612 features. Both hosts use NFS. This supports delayed visibility without proving the storage cause. The HTML report loads independently.

Cover both map controllers and the three immediate GeoJSON consumers. Extend the subcatchments fragment with lengths, slope distribution and optional overland flow element (OFE) counts. Preserve the [saved outlet behavior](../../ui-docs/controller-contract.md#report-pages-and-optional-outlet-controls). Exclude changes to models, queue jobs, storage, project settings, authorization and deployment.

## Complexity and risk

Budget one shared browser retry policy, narrow resource error handling and one read-only report calculation. Use existing templates, readers and dependencies. No new services, writes, endpoints or stored fields. Security impact is low. Keep run authorization, verification and path selection intact. No dedicated security artifact is required. All thresholds and statistics describe existing output only. No model parameterization ADR applies.

## Exit criteria

Demonstrate delayed, permanent and unrelated failures with real file reads, a rendered report and browser checks. Verify immediate success, stale job cancellation, ordinary loads, both completion paths and unchanged outlet behavior. Reconcile displayed numbers with generated hillslopes and segment counts. Independently review correctness and close medium and high findings. Track the first week after any subsequent rollout for repeated missing-file traces, persistent unavailability or stale layers. A bounded read retry stays useful while worker and web visibility can diverge. Reassess if atomic visibility is established. A PR alone cannot establish incident resolution.
