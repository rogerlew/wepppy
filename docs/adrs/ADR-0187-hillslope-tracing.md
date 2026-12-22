# ADR-0187: Opt-in hillslope sediment attribution

Status: Accepted
Date: 2026-12-22

## Context and decision provenance

The WEPPpy operator approved the off-by-default checkbox and zero kg cutoff in the December 22, 2026 project conversation and requested visibility based on executable metadata. Codex implements the [control](../work-packages/20261222_sediment_tracing_card/package.md).

## Decision and rationale

Expose the existing Forest threshold in dry kg exported by one hillslope per simulated day. Keep zero for complete attribution. Choosing a positive minimum excludes new labels below it and can erase small sources from the annual accounting. Previously tagged deposits can still reach the outlet later. The threshold changes attribution only. Physical sediment routing and denominator totals stay unchanged.

Avoid always-on tracing because stored labels can substantially increase routing cost. In the [Forest measurements](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/a0bfd60047d01c1cbd59eea0e55fb3c4263be058/release/wepp_forest_rs_261221_release_notes.md#what-to-expect-from-routing-time-and-memory), adding both daily output and complete tracing increased elapsed time from 625 to 1,167 seconds in a 46-year trial. The comparison does not isolate tracing overhead. No universal speedup or preferred positive threshold follows.

## Compatibility and verification

Preserve existing defaults and checked-out controls. Confirm enabled and disabled watershed controls, threshold metadata and annual table presence with the existing executable. Disable tracing and prepare again to return to standard output.
