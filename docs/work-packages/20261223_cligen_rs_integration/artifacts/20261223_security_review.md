# Security review of CLIGEN selection

Design review on 2026-12-24 04:37 UTC at `cfa40f838`. Independent release
and configuration reviewers inspected the [surfaces](touchpoints.md).
The integrator recorded these findings. **High impact** from executable
choice, job replay, subprocess and filesystem boundaries. The implementation review below supersedes the initial design findings.

## Findings and required tests

| ID | Severity | Risk and evidence | Required control and proof | Status |
| --- | --- | --- | --- | --- |
| S1 | High | `binary_provenance.py` enforces strict metadata only for `cligen532`. The Rust basename could take the unverified path. | Dedicated fixed inventory and verifier. Tamper binary, final metadata, symlink and alternate target independently. Reject before spawn. Leave legacy verification intact. | Closed locally |
| S2 | High | Builder UI visibility cannot authorize a request. Config token merging, `set_attrs` and queued replay cross boundaries. | Apply existing auth, scopes, CSRF and project access. Check ordinary creation authorization before reservation. Allow all Builder creators without additional roles. Reject path/URL/argv, unknown IDs, private aliases and direct replay overrides. Test allowed old requests too. | Closed locally |
| S3 | High | Worker or run-writable binaries, cwd lookup, shared names and stale attempts could execute or publish unexpected bytes. | Fixed absolute program, explicit argument list, safe YAML, bounded process tree, controlled filenames under approved roots and locked publication. Verify workers cannot replace the pin. Test races, timeout, cancellation and partial output. | Closed locally |
| S4 | Medium | Release metadata, failed artifacts and logs may misattribute results or disclose paths. | No credentials, private roots or unsanitized user content in logs or public receipts. Enforce normal project authorization for Browse, downloads and archives. Exercise restore and permission denial. | Closed locally |
| S5 | High | Mapped input paths, column names, output aliases and shared cache files can cross project or attempt boundaries. | Build YAML exclusively from reviewed server mappings. Stage only project-owned regular files. Enforce size, date range and location limits at intake. Test substitution, symlinks, path traversal, malformed metadata and mismatched v2 companions before publication. | Closed locally |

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

The release and integration reviewers independently traced the new
ownership boundaries. The integrator verified corrections. The reviewer
who did not implement the importer compared the final release record,
archive and checkout and checked the protected launch path. See
[worker verification](runtime-check.md), [browser evidence](browser.md)
and [local tests](verification.md).

* **S1.** The import pins all ten files by archive digest. Worker
  verification checks both actual identities and the replacement boundary
  before use. Missing production files failed even with a checkout copy.
* **S2.** Closed request and config aliases, inherited defaults, permission
  and stale inventory paths. Job metadata includes the parsed seed and
  spatial and dataset modes. Missing payload or stale inputs fail before
  replay. Refresh preserves absence. Browser tests cover no-role creators.
* **S3.** Fresh directories and direct argv, process-group cleanup, timeout
  isolation, regular files and managed directory checks. Shared pointers
  use unique temporary files. A validated Rust projection skips legacy
  unlink logic. A failed released executable cannot publish partial files.
* **S4.** A pointer alone cannot attest a climate. The reader requires a
  matching completed receipt, mode, route, version, filename and active
  digest. Missing, linked, excessively large and deeply nested invalid receipts
  suppress optional attribution. Tested archive restoration with a retired
  release. Existing Browse auth tests cover denied requests.
* **S5.** Reviewed server-owned mappings, native validation and mapped
  header and identity checks. The 1–1,000 year project limit applies to
  all four Rust continuous modes before parsing commits or direct builds
  start. A missing continuous length is invalid. Other modes compute their
  own lengths. Test 0 and 1,001 at both boundaries.

No medium or high implementation issue remains from these reviews.
[Operational checks](verification.md#deployment-boundary) remain mandatory
before deployment. They include cross-service access under actual worker,
Browse and archive identities. No production authorization or exception.
