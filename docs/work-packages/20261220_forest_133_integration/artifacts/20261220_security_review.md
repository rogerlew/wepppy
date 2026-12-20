# Security review of Forest 1.3.3

## Metadata and verdict

High impact due to executable distribution, deletion of prior results and restored project metadata. The independent security reviewer assessed `feature/forest-133` from `93f82140b` through the working tree committed as `a03f8c94e`. Contract approved December 20, 2026 at 19:01:54 UTC. Initial review at 19:15:14 UTC. Reviewed the additional direct execution fixes and approved closure at 19:22:30 UTC. No unresolved findings.

## Findings

| Severity | Finding from follow-up | Resolution |
| --- | --- | --- |
| Medium | A missing current companion could leave direct cleanup ahead of verification. | Project, batch, culvert and both prep paths check availability first. The regression test fails if cleanup occurs. |
| Low | An old queued AgFields job could invalidate preflight. Direct AgFields could invalidate signatures. | Both reject reserved Forest names before mutation. Tests retain the timestamp and refuse entry to the signature update. |

## Surface checks

- **User experience and authorization**. Keep saved values accessible for correction. Ordinary project access, session, role and report scope checks remain intact. No new tools, agent permissions or credentials.
- **Input and output**. Compare the entire versioned model and release with local values. Render trusted links only. Retain the bounded receipt read, regular-file checks, authorized interchange path and existing file identity checks.
- **Execution and supply chain**. Both roles must match published digests, notices, sidecars and runtime features. Prefix checks can reject a family only. No command, runtime, privilege, lock, enqueue or dependency changes. The four graph changes identify moved lines.
- **Network and recovery**. No new server requests at report time. Direct public links provide matching source. Keep existing diagnostics. Recover with the complete prior application and bundle together, preserving project files.

## Artifact observability and residual risk

See [validation](20261220_validation.md) and the [correctness review](20261220_correctness_review.md). Check daily channel and annual delivery files, catalog, interchange README, archived generation and contrast receipts and rendered attribution. Missing or changed data suppresses the citation. A locally consistent receipt identifies the recorded version. It cannot establish authorship independently. No production parity assessment or deployment.
