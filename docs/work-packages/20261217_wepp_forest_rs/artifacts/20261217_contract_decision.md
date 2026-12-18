# WEPP-Forest Rust contract decisions

Starting WEPPpy revision `8910a13ead44542f74a026252c864c05d3c67123`. This record collects operator decisions for milestone 1. Canonical amendments, independent contract reviews and the standalone checkpoint remain pending. No production change or deployment has been approved through this record.

## R1 — Rust binary provenance and vendoring

**Operator approved the design and initial target on 2026-12-18 at 01:20 UTC.** Use the official Linux x86-64 WEPP-Forest Rust 1.2.0 release. After qualification, vendor `wepp_forest_rs_261218` and `wepp_forest_rs_261218_hill` with their respective `.json` sidecars under `wepp_runner/bin` using the original names. See [release identities](readiness.md#identities) for the exact source, archive and executable digests.

This is an extension to the Fortran-only provenance rule. The released Rust roles have identical bytes and different duties. Verify the official release identity and each executable hash, then validate the paired names, distinct roles, source repository, branch, commit, release tag, package version and capabilities. Use verified metadata to determine engine and control format. A missing library or filename alone cannot establish Rust identity.

Retain the ELF interpreter, RPATH/RUNPATH and system-library protections in both `tools/check_wepp_binary_provenance.sh` and `wepp_runner/wepp_runner.py`. Apply the existing `libgfortran` requirement to Fortran only. Both current checks reject the verified Rust pair because it does not link that runtime. A blanket bypass would remove protections for unrelated binaries. Preserve historical releases, positional controls, saved selections and defaults.

Add the Rust qualification procedure to [binary lifecycle](../../../binary-lifecycle.md) and reconcile [runner guidance](../../../../wepp_runner/AGENTS.md) and [executable selection](../../../schemas/wepp-executable-selection-contract.md) at the contract checkpoint. Test both real roles at vendoring and launch, mismatched roles, tampered hashes, conflicting declarations, untrusted dependencies and legacy Fortran behavior. Keep the candidate outside shared discovery until the supported workflow qualifies.

## R2 — Bootstrap controls and file access

**Operator approved initial Bootstrap support and requested generic validation on 2026-12-18 at 01:23 UTC.** Keep generated `.run.toml` controls read-only under the same Bootstrap Git policy as `.run`. Preserve supported edits to climate, soil, management and slope files. Full and watershed-only no-prep jobs consume the checked-out inputs without regenerating them or switching commits.

Use the same control identity and project path checks across model versions. Compare protected controls with the trusted baseline in the actual hook. Verify the worker consumes the admitted controls. Apply a shared path check to file references, including optional inputs and passes, using the model's path base and the project's authorized roots. Preserve legitimate `../output/H1.hbp` and approved links. Reject changed bindings or references outside those roots. Use the producer's knowledge of file references when writing controls. Avoid guessing paths from arbitrary strings or duplicating a list of TOML fields in the Bootstrap hook.

Forest owns TOML keys, types and model parameter rules. WEPPpy reads only what it needs for orchestration, compatibility and safe file access. Adding an ordinary Forest setting should require no Bootstrap validator change. New file locations or changes to the workload interface still require review. This division limits maintenance drift while preserving the existing project boundary.

Reconcile the [Bootstrap Git contract](../../../schemas/bootstrap-git-input-contract.md), [Bootstrap specification](../../../weppcloud-bootstrap-spec.md) and [run input contract](../../../schemas/wepp-run-input-contract.md). Test the real hook and both no-prep paths with an unchanged generated control containing a new non-path option, an edited supported input, a changed control, valid relative and linked inputs, and an out-of-scope target. Check byte preservation through execution. R3 covers workload sizing separately.
