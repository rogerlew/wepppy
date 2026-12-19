# Security review for WEPP-Forest Rust

**Historical checklist.** See the [checkpoint](20261219_checkpoint_reviews.md), [implementation findings and fixes](20261219_implementation_reviews.md) and [closure scope](../package.md#state-at-closure) for the December 19 outcome.

**High impact, review pending** as of 2026-12-18 00:50 UTC. The planned implementation changes worker subprocesses and project file handling. The independent reviewer must record identity, date, reviewed revisions, scope and evidence against the [security template](../../../prompt_templates/security_review_template.md) and [correctness matrix](20261217_correctness_review.md).

## Threat model and surface checks

Project settings, prepared inputs and stale artifacts can influence execution. Verify the following in the implementation, including direct negative tests and valid controls. All checks are open.

| Surface | Evidence required |
| --- | --- |
| Valid states, access and secrets | Real page and worker preserve authorization, CSRF, run scope and valid legacy choices. No secrets in logs or arguments. |
| Supply chain and input validation | Installed IDs only, matched roles, release lineage, hashes, strict schemas, pinned native import and tampering tests. |
| Run tree and output paths | Check relative references, symlinks, traversal, spaces, stale files and cross-run writes under the actual worker identity. |
| Queue and subprocess | Verify argument vectors, working directory, environment, resource limits, timeout, cancellation, child cleanup and failure propagation. |
| Data integrity | Verify admission, lock and cache behavior, overlapping attempts, no-prep, partial output, retry and catalog visibility. |
| Observability and recovery | Retain safe diagnostics and release recovery evidence. Verify earlier runs remain accessible. |
| Network, tooling and deployment | Confirm no new egress, agent permissions, privileges or deployment changes. Reassess any changed surface. |

## Required direct checks

Exercise both provenance checks on matched roles and an invalid pair, plus the real Bootstrap hook and worker path validation for any admitted no-prep mode. Test inherited WQ settings, stale job identity, interrupted hard-link publication and disallowed references alongside valid project-relative and approved linked inputs.

Apply the [observability gate](../../../standards/artifact-observability-standard.md). Compare the approved R11 inventory with visible WEPP files and status before and after retry. Confirm normal authorized browser and download access, forbidden access rejection, retention under real failure, canonical archive member paths and byte-preserving restoration. Missing evidence or unapproved exclusions block approval.

## Findings and verdict

The [planning review](review-disposition.md) is complete. No implementation approval issued. Record findings with severity, reproduction, remediation and retest. Resolve every medium and high finding before closure. Independent correctness approval remains required.
