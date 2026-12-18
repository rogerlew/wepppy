# Tracker for WEPP-Forest Rust support

**2026-12-18 00:47 UTC** · [Package](package.md) · [ExecPlan](prompts/active/implementation.md) · [Readiness](artifacts/readiness.md)

## Status

Scaffold and local compatibility probes complete. Production implementation, wiring, environment qualification, publication and deployment remain open. No contract checkpoint has been approved.

## Task board

| Stage | Owner | Status and exit evidence |
| --- | --- | --- |
| 0. Establish baseline | WEPPpy | Done. Released Linux pair, example output, installed extension, pinned package and isolated source build compared. |
| 1. Decide scope and contracts | Operator and WEPPpy | Next. Agree supported modes, publication semantics and release provenance. Record reviewed ancestor revision. |
| 2. Qualify native consumers | Forest and wepppyo3 | Blocked on original Parquet compatibility and packaged HBP 2.2 support for pass readers. Require paired artifact and preflight evidence. |
| 3. Prepare and run | Runner and NoDb | Pending. Verify metadata dispatch, serialized inputs, connected passes, fresh outputs and legacy regressions. |
| 4. Wire reports and jobs | WEPPpy | Pending. Verify direct output consumption, reruns, catalog and real page. |
| 5. Accept | Independent reviewers and operator | Pending [correctness](artifacts/20261217_correctness_review.md), [security](artifacts/20261217_security_review.md), regression and environment evidence. |

## Decisions and risks

- **2026-12-18 00:43 UTC** — Operator limited this turn to scaffolding and readiness. No implementation or release changes.
- **2026-12-18 00:47 UTC** — Use the tagged 1.2.0 example for repeatable checks because the sibling working tree is on an older build. Leave the target release and production mode matrix open.
- Keep selection disabled until the supported route is proven. Merely placing a matching file under `wepp_runner/bin` affects discovery. Existing vendoring guidance assumes the Fortran source tree.
- Direct Parquet and HBP decoding have independent failure modes. Changing a source pin alone leaves the shipped extension unchanged. AgFields requires separate routing qualification.

## Verification log

**2026-12-18 00:51 UTC** — Replayed the documented commands in a second fresh directory. Both runs produced the same HBP digest and day-one outlet mass. The packaged reader rejected the pass again, the source build returned 365 days and both reproduced the two native report failures. Worktree-local wctl2 lint covered the six package files and both root pointers. The AGENTS size gate passed. WEPPpy implementation tests and worker qualification remain pending.

## Handoff

Start at milestone 1. Record the approved contract revision and review dispositions here. Track producer and consumer revisions, release hashes, preflight, real run identity, output comparisons, failure cases and remaining restrictions as separate evidence. Retain the legacy run as a control. No project data was changed.
