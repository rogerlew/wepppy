# ADR-0165: Size the prepared watershed reader for 50,000 hillslopes

Status: Accepted  
Date: 2026-12-03

## Context

On wepp1, the generated `pw0.run` for `diagonal-intersection` contained
47,582 hillslopes and occupied 1,416,623 bytes. The 1 MiB admission limit
would reject this file on a no-preparation submission. The 45-year watershed
job reached year 35 before its 30-hour RQ alarm on December 3 UTC.

## Decision

Raise the prepared watershed reader limit to 2 MiB. A generated five-digit
legacy pass record takes 30 bytes with LF line endings. Even with CRLF,
50,000 records occupy at most 1,650,000 bytes, leaving room for the fixed
prompts. Retain a bounded read and explicit overflow rejection.

Use 0.05 seconds per hillslope-year through 1,908 hillslopes, the largest
watershed in the September calibration. Above that size, provisionally allow
0.08 seconds per hillslope-year across the whole run. This gives the incident
48 hours against a roughly 39–40 hour extrapolation. Increasing the rate
globally would also lengthen budgets within the measured range. Intermediate
sizes remain poorly sampled, and the threshold can produce a step in the
allowance. Revisit it with completed runtimes from larger projects.

## Decision provenance

The operator requested native-capacity sizing and the timeout adjustment in the 2026-12-03 Codex session
(America/Los_Angeles). Codex selected the byte allowance and rate threshold and implemented both.

## Consequences and rollback

A reader can now buffer up to 2 MiB plus one overflow-detection byte before
decoding. An unbounded read would also accept full-capacity inputs but would
remove the parser resource guard. Reverting the limit restores the rejection
of valid large projects.

## Evidence

- [Calibration assessment](../investigations/20260928_wepp1_watershed_timeout_scaling/assessment.md)
- [WEPP 261121 capacity qualification](../../wepp_runner/bin/wepp_261121.json)
- [Continuous watershed runtime budget](../schemas/wepp-run-input-contract.md#continuous-watershed-runtime-budget-wrt-01)
