# Broad validation tracker

## Status

Completed 2026-12-20 22:13 UTC. Local acceptance passed on `test/broad-validation-budget` from `67faef0e7`. The 59.2% reduction met both goals. No publication or deployment. Remote timing remains an independent observation for the next CI run.

2026-12-20 21:29 UTC. Source inspection, six-case pilot and local prerequisite check complete.

## Decision log and risk

The operator approved 50% and 55% stretch with full affected-domain runs. Reviewed the most expensive files and prior failures with independent reviewers. A shared writer can affect several domains. Give contributors full-suite and per-domain commands, keep periodic coverage comprehensive and detect stale sample names. Keep the native Disturbed study independently opt-in.

## Implementation review

2026-12-20 21:42 UTC. The first ordinary collection deferred 990 domain cases. An independent readback found no unrelated losses. The sharded planner and isolation recorder also consume pytest discovery. Review found inconsistent coverage across validation phases in these tools, so both now request complete domain coverage. Passing the proposed Disturbed validation targets to the previous shard argument builder lost a directory-discovered file next to a named file. The fix preserves those files and a mixed-target test covers the failure.

The local WBT-enabled pilot exposed another intensive module that all three remote jobs skipped. The final selection retains three M3 examples and defers 65 permutations to domain validation. The final timed run started from scratch. See [review](artifacts/review.md).

## Acceptance

2026-12-20 21:46 UTC. The 62 focused tests passed. Compared all three collections by identifier. The full and targeted runs restored every deferred case. The eleven affected modules contain 1,120 cases, of which 65 remain in ordinary discovery. See [selection](artifacts/selection.csv).

2026-12-20 22:13 UTC. Broad pytest passed 14,671 tests with 565 skips, 1,154 deselections and 5,787 warnings. Measured 1,621.39 seconds against 3,977.78 seconds previously. Source and runtime fingerprints were unchanged. Stub completeness, root guidance size, documentation lint and diff checks passed. The changed-file production exception scan had no applicable files. See [validation](artifacts/validation.md) and [completed plan](prompts/completed/implementation.md).
