# ADR-0185: WEPPpy watershed pass memory

Status: Accepted
Date: 2026-12-19

## Context and evidence

[Forest job 2b72c62c-49c2-4477-b74e-7fb380fd63a4](https://forest.tail305ec9.ts.net/weppcloud/rq/job-dashboard/2b72c62c-49c2-4477-b74e-7fb380fd63a4) prepared 24,218 hillslopes but could not route the watershed. WEPP-Forest estimated a minimum of 3,394 MiB for 2002. The [reader study](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/47cd1fc784a06b3654b8e2696364c5c6b9d7cc2b/docs/work-packages/20261219_hbp_read_ahead/local-replay.md) explains how annual event volume affects the requirement.

## Decision and change summary

All WEPPpy deployments pass `--pass-memory-mib 6144` to the Forest watershed command, including watershed-only reruns and Omni contrasts. This replaces the implicit 1,024 MiB budget for these launches. The standalone binary keeps its default. Thread counts, hillslope commands, report formats and scientific parameters stay unchanged.

## Decision provenance

The WEPPpy operator requested 6 GiB in the Forest deployment discussion with Codex on December 19, 2026 at 20:01 PST. The operator owns the decision and Codex implements it.

## Rationale and alternatives

One launcher default gives the measured annual requirement headroom across deployments. A per-host override would leave unconfigured workers on the failing default. Automatically retrying with a larger allocation would make peak demand less predictable.

## Consequences and rollback

The budget applies to pass buffering per simultaneous watershed. Forest allocates according to the data. Routing, reports and other jobs need additional memory. Monitor worker memory pressure and concurrent jobs. If the target exceeds available capacity, reduce concurrency or revert the launcher change. Reverting restores the original failure for large years.
