# 1.3.2 integration tracker

Started 2026-12-20 15:43 UTC on feature/forest-132-integration from e92b915daeee74d04c154b3dc0e3bc155b755e11.
[Package](package.md) · [Plan](prompts/completed/implementation.md) · [Decision](artifacts/20261220_contract_decision.md)

The operator requested the complete WEPPpy work package with production rollout and visualization deferred. Preserve the original executable identity on old projects. Check the release and run artifacts directly before making completion claims.

Both reviews approved the checkpoint in 5511e8658. See [performance evidence](package.md#hillslope-sediment-tracing-and-capacity-planning) for the decision to retain opt-in tracing and zero cutoff.

2026-12-20 15:59 UTC. Approved operator notes revision 1.1 in [model PR 32](https://github.com/wepp-in-the-woods/wepp-forest-rs/pull/32). Verified all six published asset IDs and digests unchanged after editing the release description. Compared the downloaded Linux bundle with the retained archive and verified its SHA-256 before extraction. Both roles passed the ELF provenance gate. The first 82 isolated tests passed. A temporary test image override and read-only browser dependency checkout passed all five broad preflight checks. Deployment is separate.

2026-12-20 16:07 UTC. The [correctness](artifacts/20261220_correctness_review.md) and [security](artifacts/20261220_security_review.md) reviewers closed their findings. The implementation in `427a8e2ba` passed 1,014 focused cases with three skips. The broad suite runs against that snapshot. The separate `feature/forest-132-reviewed` worktree carries `44db2bd51` to check the completed baseline before Omni reuse, update graph line references and synchronize the documentation stub. It preserves the original test checkout. See the [validation record](artifacts/20261220_validation.md).

2026-12-20 16:11 UTC. Final focused rerun passed 1,015 tests with two optional vector skips, including the worker round trip and the corrected-selector guard. Verified public source, version DOI and approved notes by direct download. Frontend tests, stubs, provenance, documentation and graph checks passed. See [PR 866](https://github.com/rogerlew/wepppy/pull/866). Local integration scope complete. Leave live parity, monitoring and rollout to a separate operator action. Repository-wide results and remote integration are separate observations.
