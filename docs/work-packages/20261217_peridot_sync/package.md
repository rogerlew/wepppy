# Keep WEPPpy current with Peridot

The operator requires a WEPPpy update after every Peridot commit. Install all four executables locally, verify their provenance and generated outputs, and give both repositories a release procedure with automatic drift detection. Existing run data and remote deployments are outside this change.

Security impact is low. Use the existing trusted native build environment and read-only public source checks. No new credentials, services, runtime dependencies or permissions. No dedicated security review required. The complexity budget covers a build and check tool, manifest, tests and a read-only producer check.

See the [tracker](tracker.md) for status.

Local qualification completed 2026-12-18 UTC. The [release procedure](../../dev-notes/peridot-release.md) and [verification evidence](artifacts/20261217_correctness_review.md) cover all four binaries. The public sync workflow verifies the consumer after integration.
