# Security review of the Rosetta integration

29 December 2026 · Codex · WEPPpy feat/forest-rosetta-rs with wepppyo3 9a3b669

## Triage and scope

High review scope because the change updates image inputs. Review covers
Cargo, the py312 package, host bootstrap, the Docker build stages, development
mounts and the publication workflow. The approved source is the published
rosetta-ptf 0.1.0 release and its embedded models. Existing package-index,
GitHub and mounted development checkout trust assumptions still apply.

## Review

- No route, authorization, request, credential, queue, CI permissions or
  job network changes. Inference accepts ordinary numerical survey fields.
  It loads no user-selected model, pickle, database or filesystem path.
- The previous checkout and its LFS fetch leave the installation path.
  The new dependency comes through the existing package index with exact
  versions in Cargo and Python. The wheel contains NumPy bindings and an
  inventory of compiled dependencies. Package versions alone do not
  authenticate the registry. The published native commit pins the compiled
  extension. See the [native receipt](https://github.com/wepp-in-the-woods/wepppyo3/blob/9a3b669/docs/release-provenance.md).
- The [survey contract](../../schemas/forest-rs-soil-producer-contract.md#native-rosetta-estimates)
  preserves absent optional inputs, valid survey pairs and measured zero.
  Tests cover partially missing values, invalid water pairs, out-of-range
  density, skipped horizons and stale native bindings. Batch errors
  propagate before writing survey results. Python callbacks and silent
  model fallback are absent.
- A local Docker build fetched the exact GitHub revision via the CI ADD
  instruction. Both wheel and native extension imported as the image user.
  A second image verified that the legacy import was unavailable.
  No runtime deployment, host environment update or registry push occurred.

## Findings and disposition

The local RustSec database (1,691 advisories) with cargo audit --no-fetch
reported identical IDs on the base and candidate wepppyo3 workspace locks.
Both had seven vulnerability findings and 42 warnings, including the
pre-existing PyO3 0.22.6 advisories RUSTSEC-2025-0020 and RUSTSEC-2026-0177.
No Rosetta or Rayon advisory appeared. The Rosetta v0.1.0 Rust lock,
including its own Python bindings, returned no findings in that database.
These are offline dependency checks. They do not certify the image or
resolve the workspace's existing findings.

The integration review passed with no new unresolved medium or high finding.
Keep the PyO3 and workspace dependency review separate. Maintain the bundled
Rosetta license and verify the mounted package version before adoption.
