# Correctness and user experience review for WEPP-Forest Rust

**Historical checklist.** See the [checkpoint](20261219_checkpoint_reviews.md), [implementation findings and fixes](20261219_implementation_reviews.md) and [closure scope](../package.md#state-at-closure) for the December 19 outcome.

**Pending** as of 2026-12-18 00:50 UTC. No implementation reviewed. The independent reviewer must record their name, date, base, checkpoint and candidate revisions, affected contracts and direct evidence using the [review template](../../../prompt_templates/correctness_review_template.md). See [readiness](readiness.md) and the separate [security review](20261217_security_review.md).

## User outcome and valid states

Verify a compatible project can reload the chosen release, run both stages and see fresh reports. Exercise these states separately from the approved input combinations.

| State | Required observation | Evidence |
| --- | --- | --- |
| Rust release absent | Existing projects and page remain usable | Pending |
| Empty output directory | First execution produces a complete generation | Pending |
| Populated project | Rerun and retry avoid stale results and preserve unrelated work | Pending |
| Legacy executable or stored alias | Existing selection, positional controls and reports work | Pending |
| Unavailable saved release | Page loads and offers correction. Invalid execution is blocked. | Pending |
| Malformed metadata, hostile path or inconsistent pass | Bounded rejection and no false success | Pending |

## Errors and artifact evidence

For each reachable failure, cite the approved contract, user message, retained state and recovery test. Cover incompatible modes, no-prep mismatch, missing requested inputs, timeout, partial batch, routing failure and unreadable native tables. Verify optional output absence separately.

Trace a real request through locked reload, TOML readback, exact consumed files, fresh HBP and direct tables, native derived products and displayed results. Record project and environment, comparisons, legacy control and highest supported completion claim. The [standalone probe](readiness.md#results) covers only a subset of these boundaries.

## Artifact observability and recovery

Apply the [observability gate](../../../standards/artifact-observability-standard.md). Compare the approved R11 inventory with the single WEPP working set before and after retry. Check normal browser and download access to controls, intermediates, provenance, diagnostics and partial or failed work. Verify archive member names and byte-preserving restoration of real successful and failed attempts. Record any explicitly approved exception. Missing evidence blocks approval.

Test failure after loss publication and before reporting, cleanup, stale jobs, damaged manifests and rerun after changed inputs. Verify retained history, distinct current status, full and subset catalog fields and successful recovery. Compare dates, units, null peaks, hill mappings and derived values with a direct run.

## Findings and verdict

The [planning review](review-disposition.md) identified these cases. Independent implementation assessment remains pending. Record severity, evidence, owner, disposition and retest per finding. Hold closure until all medium and high findings are resolved.
