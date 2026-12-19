# Omni scenarios and contrasts with WEPP-Forest

**Closed 2026-12-19 UTC · implemented and verified locally on Forest**

[Completed ExecPlan](prompts/completed/implementation.md) · [Tracker](tracker.md) · [Reproducible routing experiment](artifacts/routing-probe.md)

The [tracker](tracker.md) records application, worker and browser qualification. The final [archive round trip](artifacts/20261219_completed_archive.md) verified completed Omni comparisons under the existing archive and restore jobs.

## User outcome

A modeler with a completed Forest baseline can run an Omni treatment, compare the resulting child project with the baseline and evaluate treatment on selected hillslopes. Changing a selection routes a different combination of existing hillslope histories. It must leave the source projects intact. Users can see which comparisons are current, inspect failures and retry without silently changing the executable.

The [previous integration](../20261217_wepp_forest_rs/package.md) explicitly excluded Omni. The [contract checkpoint](artifacts/20261219_contract_decision.md) records the scope and review decisions. See the [current contract](../../schemas/forest-native-contract.md#omni-scenarios-and-contrasts) and [worker evidence](artifacts/20261219_qualification.md) for the verified cases and remaining limits.

## Scope and ownership

| Work | Owner and acceptance |
| --- | --- |
| Scenario | WEPPpy prepares child-owned inputs after existing treatments, runs one native hillslope batch, routes the watershed, completes native reports and records the dependency chain. |
| Contrast | WEPPpy resolves one whole binary hillslope pass (HBP) per WEPP ID from the control or treatment. Forest routes the selected histories once. Verify the new watershed outputs before publishing comparison results. |
| Selection and lifecycle | Retain all four selection modes, dry runs, exclusions, stable IDs, per-run status, retries, direct execution and the existing Redis Queue (RQ) graph. Reuse only results associated with the current sources and options. |
| Users and reviewers | Model owners check treatment and numerical evidence. WEPPcloud and RQ maintainers check pages, queue behavior and resource use. Independent reviewers check correctness and security. |

Start with continuous, supported Forest baselines and the existing [Omni eligibility rules](../../schemas/omni-baseline-contract.md). Include burn severity, dependent treatments, agriculture, multi-OFE and chemistry cases in the qualification matrix. Record explicit limits for unqualified cases. Keep Fortran projects, historical reports and saved settings usable. No changes to model physics, treatment parameters, execution defaults, production systems or upstream binaries are authorized here.

## Forest dependency decision

**No Rust change is required for the core routing interface.** The [routing probe](artifacts/routing-probe.md) mixed passes from two independent batches. All 14 tables matched a jointly generated reference on 1.2.1 and 1.2.2. The December 19 operator request adds [vendoring the published 1.2.2 pair](artifacts/20261219_vendoring_122.md) to this package. Keep the existing 261219 executable names and saved project choices. Keep one quiet batch per scenario and zero hillslope batches per native contrast.

Two possible extensions have separate costs. The native watershed emits a fixed Parquet set and optional outlet timing. It has no plot_pw0.txt equivalent. Decide how to present native output choices before changing the UI. Exact legacy plot support or selective suppression at the writer would warrant a Forest request if required. A contrast does not currently require a combined hillslope summary. If cross-generation TotalWatSed3 becomes a requirement, specify its groundwater, date and provenance semantics separately. Never blend full-project summaries or fabricate a single-source receipt.

## Complexity budget and fidelity

Target faithful behavior in the existing Omni services, NoDb, runner, RQ and report consumers. Reuse the installed pair and current job topology. No new services, queues, dependencies, storage systems, privileges or model interfaces. Prefer bounded references to validated inputs over copying every pass for each contrast. Measure disk, reads and concurrency on a real workload. Require evidence of a failed simpler approach and recovery costs before escalating. No parameterization change is proposed. Apply the [ADR standard](../../standards/parameterization-adr-standard.md) if that changes.

## Generated artifact validation and closure

Trace UI choices through reloaded state, controls, source IDs and exact executable inputs to new child tables, compiled Omni summaries and visible results. Compare against direct routing and a fresh combined reference with explicit units and tolerances. Retain successful, failed, retried, reused and invalidated cases including actual job trees and unchanged source evidence. Apply the [artifact validation standard](../../standards/generated-artifact-validation-standard.md). A scaffold or CLI replay alone cannot close this package.

**Security impact is high** because the implementation will read across project directories and invoke worker processes. Require independent dated correctness and dedicated security artifacts per the [review gates](../README.md#security-review-gate). Resolve all medium and high findings before closure. Distinguish implementation, wiring, local and environment validation, integration and deployment. No production access or release work is part of this package.
