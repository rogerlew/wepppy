# Security review for WEPP-Forest Rust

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

## Findings and verdict

No approval issued. Record findings with severity, reproduction, remediation and retest. Resolve every medium and high finding before closure. Independent correctness approval remains required.
