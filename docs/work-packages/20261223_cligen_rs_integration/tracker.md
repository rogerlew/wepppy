# CLIGEN integration tracker

[Brief](package.md) · [Active ExecPlan](prompts/active/implementation.md) · [Proposed checkpoint](artifacts/20261223_contract_decision.md)

## Status and task board

2026-12-24 04:40 UTC • Scaffold reviewed locally. Awaiting product decisions.
No implementation, wiring, remote integration, deployment or migration.

- [x] Trace project creation through final model inputs and enumerate bypasses.
- [x] Compare installed and released generators with unchanged station inputs.
- [x] Dispatch design reviews and record the dispositions below.
- [ ] Decide access, frozen ID, pilot scope, positive burns and observed phase.
- [ ] Ratify canonical contracts with two independent reviews and a standalone ancestor commit.
- [ ] Execute the wired pilot and retain runtime, recovery, performance and deployment-readiness evidence.
- [ ] Resolve implementation findings and record separate integration and environment receipts.

## Decisions and progress

- 2026-12-24 04:30 UTC. Operator limits choice to config and Config Builder.
  Integrator used `docs/cligen-rs-integration` from `origin/master` at
  `cfa40f838e9cf70d723dc68b3e06d9c8e24dc1b6`. Deployment checkout untouched.
- 2026-12-24 04:32 UTC. [Linux comparison](artifacts/comparison.md)
  matched both omitted and zero cases and diverged at all positive burns tested.
- 2026-12-24 04:38 UTC. Proposed creation-only selection and limited pilot.
  Defer public preset registration, K10-sensitive paths, observed quality
  changes and v2 adoption. Operator has not approved those choices.

## Independent review dispositions

| Reviewer | Finding | Scaffold response |
| --- | --- | --- |
| Configuration and follow-up review | New presets leak into ordinary discovery and writer-off paths. Updates can add defaults, and replay and generic attributes can bypass a UI restriction. | Defer preset registration. Require a flattened pilot project, explicit creation permission and negative discovery tests. Preserve omission across updates and replay. |
| Runtime and follow-up review | Positive burns differ, the observed convergence warning can precede exhaustion, early cleanup can lose prior work, and publication accepts flat files. | Limit modes, preflight before clearing, preserve raw and active identities and isolate attempt evidence. Clarified job display vs retry ownership and combined logs. |
| Release and security review | Legacy strict basename excludes Rust. Candidate and published sidecars have different identities. Effective worker mounts matter. | Use separate Linux release pins and protected installation. Require production-equivalent tests. Added sidecar verification to the direct probe. |

These independent read-only reviews concern the scaffold. They do not
ratify future amendments or accept residual risk. Follow the
[correctness findings](artifacts/20261223_correctness_review.md) and
[security findings](artifacts/20261223_security_review.md) through implementation.

## Scaffold checks

2026-12-24 04:40 UTC. Replayed the embedded [comparison](artifacts/comparison.md)
with pinned ZIP, executable, final sidecar and fixture hashes. All ten pairs
reproduced the recorded digests and differing-line counts. Checked the ten
Markdown files with worktree-scoped `wctl doc-lint`, reviewed `uk2us`
previews, and ran `tools/check_agents_size.sh AGENTS.md` and
`git diff --cached --check`. No new spelling changes indicated. Retained
unrelated historical spellings in the project tracker.

## Verification and handoff

Use the [inventory](artifacts/touchpoints.md) for change ownership and the
[ExecPlan](prompts/active/implementation.md) for commands. Test accessible
pages, immutable historical identities, denial before mutation and the
full artifact chain. Preserve anonymous and ordinary access where already
authorized. The next step is operator disposition of the brief's decision
table before contract amendments. No production tests claimed.
