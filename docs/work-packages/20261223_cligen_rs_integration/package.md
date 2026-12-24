# Select CLIGEN at project creation

Scaffold for operator review • 2026-12-24 04:40 UTC • Pacific start 2026-12-23

[Proposed contract](artifacts/20261223_contract_decision.md) · [Tracker](tracker.md) · [ExecPlan](prompts/active/implementation.md) · [Touch points](artifacts/touchpoints.md) · [Binary comparison](artifacts/comparison.md)

## Decision already made

Executable selection belongs in project configuration and Config Builder only.
Keep Climate Options, WEPP Exec, ordinary run APIs, batch parameters and query
overrides free of generator controls. Keep seed, station database and WEPP
model selection independent. Read-only build attribution is useful even when
a user cannot change the generator.

## Decisions for the operator

| Decision | Recommendation | Reason |
| --- | --- | --- |
| Authority | Use project-owned config and an Admin/Root-only creation field in Builder. Defer listing a preset. Preserve ordinary project execution permissions. | Builder has a public-facing client and a server API. Granting all creators or PowerUsers access would broaden the pilot. |
| Selection lifetime | Use `[climate] cligen_binary` with closed IDs `cligen532` and `cligen-rs-6.0.0`. Omission preserves legacy. Freeze at creation, including across updates and forks. | A versioned ID avoids moving a project to a different random stream on upgrade. Recreate to switch during the pilot. |
| First supported use | Qualify Linux x64, Vanilla, Single, no scaling, an unchanged 2015 US station and omitted/zero seed. Limit the pilot to controlled projects. | The two binaries matched here. The public seed and mode controls permit combinations a hidden selector cannot silently change. |
| Positive seeds | Require explicit upstream K10 compatibility before offering seed-compatible Rust projects generally. For the pilot reject positive effective burns on 6.0.0. | Both modes diverged at 17, 12345 and 99999. Accepting the Rust stream as a distinct scientific result is a separate option requiring an explicit decision and revised contract. |
| Observed inputs | Next qualify existing PRN replay after agreeing on quality warnings and derivative provenance. Evaluate mapped Parquet v2 separately. | Today’s PRN padding, wind, dew point and radiation edits affect the consumed text. A3 changes the forcing and artifact contracts. |

The ID names, roles, pilot limits and release handling above are proposals.
Only the selection surface is settled. Never silently fall back, drop a seed,
clamp it to zero or substitute a donor. Before broad use either support all
combinations exposed to a project or constrain its existing options through
an approved capability contract. Keep a hidden engine choice from turning
ordinary edits into unexplained failures.

**Selection and execution are separate decisions.** Recommend a privileged
creation field. Existing authorized users can rebuild from the frozen
selection and forks inherit it. Revoking creation permission prevents new
selections. If execution must also be restricted, use the
[feature access contract](../../schemas/feature-access-governance-contract.md)
and a separately approved group-only rollout. No new Internal interface or
publicly discoverable named preset for the pilot.

## Objective and scope

Give a project author a reproducible alternative to the installed
`5.323-k10.1` generator. First prove a project can retain its selection
through a real queued build, produce a climate, display reports and run WEPP.
Retain existing projects, CLIGEN station catalogs, weather inputs, WEPP
executables, production defaults and existing citations. No changes to
CLIGEN, Forest, downstream readers or deployed hosts in this scaffold.
No global default switch, automatic migration, new endpoint, PATH selection,
new runtime downloads or general user control.

**Complexity budget.** Use one reviewed Linux distribution, one config
field, the existing Builder and queue, a small Python adapter with existing
PyYAML, and current project files and locks. No new services, tables,
privileges or Python dependencies. Use the owned Rust port. Before adoption
record license, dependency and performance evidence on representative runs
under the [dependency standard](../../standards/dependency-evaluation-standard.md).
The comparison measures compatibility only.

## Fidelity and acceptance

This is scaffold/surrogate discovery. It cannot close implementation.
The named successor is the **wired pilot** in milestones 1–4 of the
[ExecPlan](prompts/active/implementation.md). Target faithful extraction
of the existing workflow for approved cases. Separate adapter implementation,
project wiring, environment validation, deployment and retirement decisions.
The operator owns scientific policy and scope. WEPPpy maintainers own
configuration, model execution and review. Release operators own installation.

Require direct readback of Builder review or approved config, the flattened project file and
`config-manifest.json`, reloaded project state, admitted queue attempt,
executed binary and runspec, generated bytes, final climate and reports,
exact WEPP inputs and a fresh WEPP result. Test old projects and failed
rebuilds alongside the opt-in case. See [correctness](artifacts/20261223_correctness_review.md)
and [security](artifacts/20261223_security_review.md). Security impact
**high** due to worker subprocesses, config authority and file publication.
Dedicated independent reviews required. Close all medium/high findings before
implementation closeout. No parameterization changes are proposed. Apply the
[ADR gate](../../standards/parameterization-adr-standard.md) before changing
scientific defaults, formulas, thresholds, conversions or fallback rules.

## Contract checkpoints

Amend the [project-owned config](../../schemas/project-owned-config-contract.md),
[agent API](../../schemas/rq-engine-agent-api-contract.md) and
[seed](../../ui-docs/contracts/climate-cligen-seed-contract.md) contracts
before wiring. Add a CLIGEN-specific selection contract under `docs/schemas/`
and extend [binary lifecycle](../../binary-lifecycle.md). Preserve the
[WEPP executable](../../schemas/wepp-executable-selection-contract.md)
and [report lineage](../../schemas/climate-parquet-lineage-contract.md)
contracts. This proposal grants no production authority.

Related evidence includes [CLIGEN provenance](../20261005_cligen_binary_provenance/package.md),
[station ranking](../20261218_cligen_station_ranking/package.md) and
[Forest 1.3.3](../20261220_forest_133_integration/package.md).
