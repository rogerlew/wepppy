# Security review of CLIGEN selection

Design review on 2026-12-24 04:37 UTC at `cfa40f838`. Independent release
and configuration reviewers inspected the [surfaces](touchpoints.md).
The integrator recorded these findings. **High impact** from executable
choice, job replay, subprocess and filesystem boundaries. This is a
preliminary threat assessment. Implementation sign-off remains open.

## Findings and required tests

| ID | Severity | Risk and evidence | Required control and proof | Status |
| --- | --- | --- | --- | --- |
| S1 | High | `binary_provenance.py` enforces strict metadata only for `cligen532`. The Rust basename could take the unverified path. | Dedicated fixed inventory and verifier. Tamper binary, final metadata, symlink and alternate target independently. Reject before spawn. Leave legacy verification intact. | Open |
| S2 | High | Builder UI visibility cannot authorize a request. Config token merging, `set_attrs` and queued replay cross boundaries. | Apply existing auth, scopes, CSRF and project access. Check ordinary creation authorization before reservation. Allow all Builder creators without additional roles. Reject path/URL/argv, unknown IDs, private aliases and direct replay overrides. Test allowed old requests too. | Open |
| S3 | High | Worker or run-writable binaries, cwd lookup, shared names and stale attempts could execute or publish unexpected bytes. | Fixed absolute program, explicit argument list, safe YAML, bounded process tree, controlled filenames under approved roots and locked publication. Verify workers cannot replace the pin. Test races, timeout, cancellation and partial output. | Open |
| S4 | Medium | Release metadata, failed artifacts and logs may misattribute results or disclose paths. | No credentials, private roots or unsanitized user content in logs or public receipts. Enforce normal project authorization for Browse, downloads and archives. Exercise restore and permission denial. | Open |
| S5 | High | Mapped input paths, column names, output aliases and shared cache files can cross project or attempt boundaries. | Build YAML exclusively from reviewed server mappings. Stage only project-owned regular files. Enforce size, date range and location limits at intake. Test substitution, symlinks, path traversal, malformed metadata and mismatched v2 companions before publication. | Open |

## Supply chain and runtime

Use the reviewed [6.0.0 release record](https://github.com/rogerlew/cligen-rs/blob/6041eee3f49e4175877747942e11339148afe9ca/release/records/v6.0.0.json).
Select `inventory.targets.x86_64-unknown-linux-gnu`. The qualification
metadata digest describes a candidate. Only the final sidecar identifies
a published release.

| Linux pin | SHA-256 |
| --- | --- |
| ZIP | `d0f8d41619364d5cd92c374f26f5b561d27eda1d8110416bcc05fa596d612a31` |
| `cligen` | `6a23dbf0d25227974520c42a7022e02998d1858066215592b31db2e9f4d4e7d9` |
| `cligen.json` | `3a0aff12483f3bd3ead70a802e205f61b59901b87ee2adc4d0bd10d780333812` |

At import, compare the pinned bytes, size, release status, generator role,
target, version, commit, build run `51496488448`, DOI
`10.5281/zenodo.25587163`, complete feature object and notices. Probe
`--version` and `capabilities --json` only after integrity verification.
At runtime bind the approved pair once per logical build on a protected
installation. Do not repeatedly parse a release tree or spawn probes per hill.
Test the effective Docker mounts, permissions and tool path. No shell,
network fetch, new privilege, signing secret, agent tool or CI change.

## Evidence and disposition

The [probe](comparison.md) verified two binaries and compared outputs.
It exercised no authorization, worker or project persistence boundary.
Require the [artifact chain](20261223_correctness_review.md), security
regressions, identity logs and rollback rehearsal. No exceptions or accepted
residual risks. Independent implementation reviewer and package owner
sign-off pending. No open medium/high finding may remain at closeout.
