# WEPP-Forest Rust contract decisions

Starting WEPPpy revision `8910a13ead44542f74a026252c864c05d3c67123`. This record collects operator decisions for milestone 1. Canonical amendments, independent contract reviews and the standalone checkpoint remain pending. No production change or deployment has been approved through this record.

## R1 — Rust binary provenance and vendoring

**Operator approved the design and initial target on 2026-12-18 at 01:20 UTC.** Use the official Linux x86-64 WEPP-Forest Rust 1.2.0 release. After qualification, vendor `wepp_forest_rs_261218` and `wepp_forest_rs_261218_hill` with their respective `.json` sidecars under `wepp_runner/bin` using the original names. See [release identities](readiness.md#identities) for the exact source, archive and executable digests.

This is an extension to the Fortran-only provenance rule. The released Rust roles have identical bytes and different duties. Verify the official release identity and each executable hash, then validate the paired names, distinct roles, source repository, branch, commit, release tag, package version and capabilities. Use verified metadata to determine engine and control format. A missing library or filename alone cannot establish Rust identity.

Retain the ELF interpreter, RPATH/RUNPATH and system-library protections in both `tools/check_wepp_binary_provenance.sh` and `wepp_runner/wepp_runner.py`. Apply the existing `libgfortran` requirement to Fortran only. Both current checks reject the verified Rust pair because it does not link that runtime. A blanket bypass would remove protections for unrelated binaries. Preserve historical releases, positional controls, saved selections and defaults.

Add the Rust qualification procedure to [binary lifecycle](../../../binary-lifecycle.md) and reconcile [runner guidance](../../../../wepp_runner/AGENTS.md) and [executable selection](../../../schemas/wepp-executable-selection-contract.md) at the contract checkpoint. Test both real roles at vendoring and launch, mismatched roles, tampered hashes, conflicting declarations, untrusted dependencies and legacy Fortran behavior. Keep the candidate outside shared discovery until the supported workflow qualifies.
