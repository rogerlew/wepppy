# Verify the packaged Forest reader in WEPPpy

## Purpose and context

Readers need to catalog original Forest Parquet and report daily hillslope pass (HBP) 2.2 data. Follow docs/prompt_templates/codex_exec_plans.md. Keep the existing startup refusal when the loaded package differs from the approved release.

## Progress

- [x] 2026-12-18 23:56 UTC. Verified the upstream merge tree and reproduced rejection before handoff.
- [x] 2026-12-18 23:57 UTC. Paired revision and digest.
- [x] 2026-12-19 00:27 UTC. Built the pinned-base CI image, checked startup, reader outputs and focused gates.
- [x] 2026-12-19 00:34 UTC. Repeated startup and readback on the runtime image and verified input hashes.

## Surprises & Discoveries

Only CLIGEN station ranking changed upstream since review. The standalone publication job overrides the runtime revision.

## Decision Log

On 2026-12-18 UTC Codex chose separate local image tags and the default pinned CI base to expose stale native layers.

## Plan of work and concrete steps

From the task root set WEPPPYO3_REF to 3a8cd83dad2941ed29f6b175832a7bbd2c74e8be in docker/Dockerfile, docker/Dockerfile.test and .github/workflows/publish-weppcloud-image.yml. Pin its Git blob SHA-256 in docker/wepppyo3-interchange-preflight.py and the existing startup test. Record supported profiles in docker/README.md. Build with docker build -f for each Dockerfile from the repository root, passing the publication arguments to the runtime. Run wctl run-pytest tests/docker/unit/test_wepppyo3_interchange_startup_contract.py and check the baked module in disposable containers.

## Validation, interfaces and recovery

Require web and worker handoff with the new binary, rejection on old digest or wrong path, all 58 retained catalogs in both modes and verified Grand Lake daily values. Repeat with fresh disposable names. Preserve the existing application and corresponding native package together for rollback. No publication or deployment.

## Outcomes & Retrospective

The old preflight exited 1 on the new digest. Both candidate images accepted it and rejected the old one. The installed preset selected a stale bind. Disposable services and writable web output storage resolved the test setup failures reproduced on the parent. See the [exact commands](../../artifacts/reproduce.md) and [results](../../artifacts/20261218_correctness_review.md).

Initial plan recorded before changing the pins.

Updated after the CI run to separate verified overlay behavior from pending runtime evidence.

Closed after runtime verification. The local decision covers reader adoption only.
