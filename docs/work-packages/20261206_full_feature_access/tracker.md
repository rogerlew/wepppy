# Full feature access tracker

- The maintainer approved the durable grant for dev-agent across deployments. Implementation, independent security review and operational readback are in progress.
- The grant and migration are implemented in `42c3bbb0c`. All 592 focused checks passed, including a previously issued signed run token, newly registered groups and revocation. The independent security review accepted the existing authenticated Admin boundary. [Review](artifacts/20261206_security_review.md)

- The owner scheduled the production dev-agent grant for the next planned wepp.cloud release. After the normal integrated deployment applies the migration, a signed-in production grant administrator adds permanent Full feature access to the existing verified account 5750 and checks effective access with a token issued before the grant. Record the release SHA and the attributed grant event. [Rollout handoff](artifacts/live-rollout.md#production-release-and-grant)
