# Forest 1.3.3 tracker

2026-12-20 19:01 UTC. Started from 93f82140b6db6cff116e2ad41e72af96199b72fa on feature/forest-133. [Upstream qualification](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50665514350) passed. Source rebuilding in progress. [Checkpoint](artifacts/20261220_contract_decision.md) pending independent reviews.

Approved contract checkpoint `1800158f2febb46e01d2ba5763890fa715f3a89f` precedes implementation. Both reviewers accepted the amended scope.

2026-12-20 19:19 UTC. [Release 261222](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261222) and [record](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/ad09aa34e09f3df5c6c1cb675f0bd583e4100a53/release/records/wepp_forest_rs_261222.json) verified. Installed the public Linux pair. Initial check passed 1,020 tests with three skips, including successful restore of the actual traced 1.3.2 archive. Independent security review approved. Correctness review found direct cleanup and AgFields gaps in the existing pre-mutation requirement. Apply that same contract to direct, project, batch and culvert runs, positional-only AgFields and SWAT recall. Keep standalone cleanup and historical reads unchanged.

2026-12-20 19:25 UTC. [Correctness](artifacts/20261220_correctness_review.md) and [security](artifacts/20261220_security_review.md) approved after correcting the gaps, including a missing active companion and queued AgFields preflight invalidation. Implementation `a03f8c94e`, Roads review `1effc9bc0`. [Local evidence](artifacts/20261220_validation.md) and [completed plan](prompts/completed/implementation.md). Repository validation and integration receipts follow on the pull request. No deployment.
