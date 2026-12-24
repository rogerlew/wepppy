# CLIGEN integration tracker

[Brief](package.md) · [Completed ExecPlan](prompts/completed/implementation.md) · [Approved checkpoint](artifacts/20261223_contract_decision.md)

## Status and task board

Closed 2026-12-24 UTC • Local implementation and validation.
[Qualification evidence](artifacts/verification.md) · [Worker image](artifacts/runtime-check.md) · [Browser](artifacts/browser.md).
Deployment and production data changes remain outside this work.

- [x] Trace project creation through final model inputs and enumerate bypasses.
- [x] Compare installed and released generators with unchanged station inputs.
- [x] Dispatch design reviews and record the dispositions below.
- [x] Confirm unrestricted Builder visibility, comprehensive coverage and both observed routes.
- [x] Document K10 and verify v2 with the released Linux binary.
- [x] Decide lifetime, input policy, seed guarantee, mapped transformations and warning semantics.
- [x] Ratify canonical contracts with two independent reviews and a standalone ancestor commit.
- [x] Execute full integration across all active generator paths and retain runtime, recovery, performance and deployment-readiness evidence.
- [x] Resolve implementation findings and record separate integration and environment receipts.

## Decisions and progress

- 2026-12-24 04:30 UTC. Operator limits choice to config and Config Builder.
  Integrator used `docs/cligen-rs-integration` from `origin/master` at
  `cfa40f838e9cf70d723dc68b3e06d9c8e24dc1b6`. Deployment checkout untouched.
- 2026-12-24 04:32 UTC. [Linux comparison](artifacts/comparison.md)
  matched both omitted and zero cases and diverged at all positive burns tested.
- 2026-12-24 04:38 UTC. Proposed a narrow initial scope. Superseded.
- 2026-12-24 04:48 UTC. Operator requested comprehensive coverage, no
  Builder role restriction, both observed routes and K10 documentation.
  Field replay isolated all measured differences to relative time to peak.
- 2026-12-24 04:49 UTC. [Mapped probe](artifacts/mapped-probe.md) passed
  the A3 release audit, including six fixtures and typed versus text traces.
- 2026-12-24 04:53 UTC. Revised the package after independent reviews.
  Recommend creation-time pinning because the config updater preserves
  existing selections. No in-place switch has been authorized.

## Independent review dispositions

| Reviewer | Finding | Scaffold response |
| --- | --- | --- |
| Configuration and follow-up review | New presets leak into ordinary discovery and writer-off paths. Updates can add defaults, and replay and generic attributes can bypass a UI restriction. | Use ordinary creation permission and a flattened project. Preserve omission across updates and replay. Test existing preset, alias and discovery paths. |
| Runtime and follow-up review | Positive burns differ, the observed convergence warning can precede exhaustion, early cleanup can lose prior work, and publication accepts flat files. | Cover all active modes, preflight before clearing, preserve raw and active identities and isolate attempt evidence. Clarified job display vs retry ownership and combined logs. |
| Release and security review | Legacy strict basename excludes Rust. Candidate and published sidecars have different identities. Effective worker mounts matter. | Use separate Linux release pins and protected installation. Require production-equivalent tests. Added sidecar verification to the direct probe. |
| Configuration re-review | Additive updates and capability refresh cannot safely switch a stored binary. | Recommend creation-time pinning and new projects to switch. Remove additional access checks. Keep observed routing explicit. |
| Producer re-review | Point and interpolated inputs differ. MACA and EDDE lack supported humidity. Existing text edits do not update v2. | Require [both input routes](artifacts/observed.md), declare each dataset route, test calendar and field alignment, preserve raw pairs and attribute derivatives. |

These initial reviews concern the scaffold. See the implementation dispositions below. Follow the
[correctness findings](artifacts/20261223_correctness_review.md) and
[security findings](artifacts/20261223_security_review.md) through implementation.

## Implementation review and local outcomes

* 05:00 UTC. Both reviewers passed the standalone amendments to EDDE and
  MACA. Checked the contract commit as an ancestor before implementation.
* 05:19 UTC. Configuration review caught inherited defaults, stale
  registry refresh and a queued seed omission. Rejected refresh drift
  and verified parsed input binding under the mutation lock.
* 05:25 UTC. Independent security review requested a completed receipt
  check, bounded optional reads, unique temporary file names and the
  continuous-year limit at both ownership boundaries. The reviewer
  confirmed the corrections. The runtime reviewer independently checked
  the final release identities.
* 05:35 UTC. Independent correctness review closed mode and symlink
  preflight, PRISM revision donor and exhaustion findings. Added actual
  legacy and Rust job-to-model runs with observed archive restore.
  Extra model cases uncovered the eager length read on vintage EDDE
  and historic PRISM state. Verified the correction for both.
* 05:39 UTC. Local implementation `68957e0031e446f71fe33067a6f3fc3d2595c4f9`.
  [Gate evidence](artifacts/gates.md) includes clean isolated receipts
  and separate baseline issues. Read the implementation
  [correctness](artifacts/20261223_correctness_review.md) and
  [security](artifacts/20261223_security_review.md) dispositions.
  [Deployment validation](artifacts/verification.md#deployment-boundary)
  remains a separate action. No production sign-off is implied.

* 06:28 UTC. The isolated broad run passed with 15,095 passes, 328 skips
  and 1,154 deselections. Corrected the disposable test environment after
  reproducing inherited archive settings on the unchanged base. All 163
  dedicated snapshot, archive and retention tests passed. The independent
  Compose type mismatch remains a base issue. Preserved upstream document
  bytes and verified relative links in their tagged source context.

## Scaffold checks

2026-12-24 04:40 UTC. Replayed the embedded [comparison](artifacts/comparison.md)
with pinned ZIP, executable, final sidecar and fixture hashes. All ten pairs
reproduced the recorded digests and differing-line counts. Checked the ten
Markdown files with worktree-scoped `wctl doc-lint`, reviewed `uk2us`
previews, and ran `tools/check_agents_size.sh AGENTS.md` and
`git diff --cached --check`. No new spelling changes indicated. Retained
unrelated historical spellings in the project tracker.

2026-12-24 04:54 UTC. Final producer review clarified unrestricted Builder
access, mapped-only calendar requirements and EDDE’s strict 120-second
timeout with no retries. Checked 12 changed Markdown files with worktree
doc-lint, spelling previews, AGENTS size and staged whitespace checks.
Kept unrelated historical tracker text unchanged. See [seed evidence](artifacts/comparison.md)
and [v2 evidence](artifacts/mapped-probe.md) for binary-only results.

## Verification and handoff

Use the [inventory](artifacts/touchpoints.md) for change ownership and the
[ExecPlan](prompts/completed/implementation.md) for commands. Test accessible
pages, immutable historical identities, denial before mutation and the
full artifact chain. Preserve anonymous and ordinary access where already
authorized. The operator approved the decision table. The checkpoint and local verification are separate from production qualification.

2026-12-24 05:00 UTC. Standalone checkpoint `6c206371a449264fb144209873ec084b2bdb1999` verified as ancestor before implementation.
