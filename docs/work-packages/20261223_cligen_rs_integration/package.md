# Integrate CLIGEN Rust 6.0.0 with WEPPpy

Closed 2026-12-24 UTC • Local implementation • Pacific start 2026-12-23

[Approved contract](artifacts/20261223_contract_decision.md) · [Tracker](tracker.md) · [ExecPlan](prompts/completed/implementation.md) · [Touch points](artifacts/touchpoints.md) · [Observed inputs](artifacts/observed.md) · [Seed comparison](artifacts/comparison.md) · [Mapped readback](artifacts/mapped-probe.md)

## Outcome

Commit `68957e003` implements selection, supervised release execution,
PRN and mapped generation, publication, attribution and regression tests.
It follows contract checkpoint `6c206371a`. The [test record](artifacts/gates.md)
covers the focused and broad runs, skipped checks, inherited Compose
failure and vendored source links. Read the [Builder guide](../../ui-docs/cligen-generator.md)
and [operator instructions](../../binary-lifecycle.md#cligen-rust-installation).
The remaining step before any rollout is the separately authorized
[environment qualification](artifacts/verification.md#deployment-boundary).
No deployment, default change, migration or WEPP Forest edit.

## Operator direction

All Config Builder creators may see and select the executable. Keep normal
creation and project permissions. Use project config and Builder only.
Keep Climate Options, WEPP Exec, ordinary run APIs, batch parameters and
query overrides free of generator controls. Seed, station database and WEPP
model choice remain independent. Show read-only attribution on results.

The **first integration is comprehensive**. Cover every active project
generator path, applicable catalogs, single and multiple climates, modified
stations, interpolation, revisions, scaling, retries and downstream use.
Both existing `.prn` replay and mapped `.parquet` generation with paired
text and v2 `.cli.parquet` are required for acceptance. Test existing file
imports and deprecated paths for unchanged behavior. No partial rollout
satisfies this package.

## Approved decisions

| Decision | Decision and consequence |
| --- | --- |
| Can a saved project switch? | Pin `[climate] cligen_binary` at creation to `cligen532` or `cligen-rs-6.0.0`. Omission keeps existing behavior. Rebuilds, updates, forks and restores keep the original selection. Use a new project to switch. Current config updates cannot replace a selection. In-place switching would need an approved operation with preview, atomic config and manifest changes, stale job rejection and invalidation of dependent outputs. |
| Which seed guarantee? | Accept each release’s native stream for the full 0–99999 range. Document [K10](../../binary-lifecycle.md#cligen-seeds-and-storm-timing) in Builder review, seed help and receipts. Automatic modified PRISM, E-OBS and AGDC can burn 12345. Require reproducibility within a pinned release. Exact positive-burn equivalence across releases would require upstream support. |
| How is observed input chosen? | Pin a separate `[climate] cligen_observed_input` policy in config and Builder. Recommend `prn` on omission. Offer `parquet` for Rust with a published dataset matrix. For datasets without supported humidity, declare PRN explicitly in that matrix. Preview the exact routes. Never infer a route from cache contents or retry a failed mapping as PRN. |
| Which weather reaches WEPP? | Keep text as the model input. Preserve native precision and humidity in immutable v2. For mapped input use supplied TD, distinguish typed and rounded storms, and preserve existing model-specific edits as labeled text derivatives. Retain PRN semantics on PRN routes. Review [scientific choices](artifacts/observed.md#scientific-decisions) and the observed warning policy before wiring. |

The operator approved these recommendations on 2026-12-23 Pacific. Never silently replace
a generator, seed, station or forcing method. Document the affected action
and recovery while keeping the project and existing results accessible.

## Objective and scope

Give a project author a reproducible alternative to the installed
`5.323-k10.1` generator. First prove a project can retain its selection
through a real queued build, produce a climate, display reports and run WEPP.
Retain existing projects, CLIGEN station catalogs, weather inputs, WEPP
executables, production defaults and existing citations. Add attribution
for Rust results. No changes to CLIGEN, Forest, downstream readers or
deployed hosts in this integration.
No global default switch, automatic migration, new endpoint, PATH selection,
new runtime downloads or generator controls outside config and Builder.

**Complexity budget.** Use one reviewed Linux distribution, two optional config
fields, the existing Builder and queue, a small Python adapter with existing
PyYAML, and current project files and locks. No new services, tables,
privileges or Python dependencies. Use the owned Rust port. Before adoption
record license, dependency and performance evidence on representative runs
under the [dependency standard](../../standards/dependency-evaluation-standard.md).
The direct probes establish binary behavior only.

## Fidelity and acceptance

Standalone probes cannot close implementation.
See the [ExecPlan](prompts/completed/implementation.md) and [local verification](artifacts/verification.md). Target faithful extraction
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
implementation closeout. Record scientific differences explicitly. Apply the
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
contracts. Deployment requires separate authority.

Related evidence includes [CLIGEN provenance](../20261005_cligen_binary_provenance/package.md),
[station ranking](../20261218_cligen_station_ranking/package.md) and
[Forest 1.3.3](../20261220_forest_133_integration/package.md).
