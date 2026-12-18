# Mill Creek station selection tracker

2026-12-18 23:28 UTC. Drafted ADR-0182 and MC-01 from the replay and user request. Independent reviews accepted with scope and triage clarifications. No implementation edits yet.
Checkpoint bfeb5f06b5deeb1bd2870918e535a572e5ca623c precedes test and implementation edits.

2026-12-18 23:37 UTC. Tests reproduced the mixed units and late dropdown replacement before the fix. Both implementation reviewers requested follow-up coverage. Read-only lists now validate station constraints and catalog identity. A keyword on the Climate facade and its stub lets list requests avoid changing Auto mode while the build caller retains the original transition. The updated regression set includes a real station POST, saved-state reload, regional ranking and Tenerife denials.

## Verification on 2026-12-18 UTC

[Correctness](artifacts/20261218_correctness_review.md) and [security](artifacts/20261218_security_review.md) reviews passed after corrections. The reviewed contract is an ancestor of the implementation.

- Before implementation, 15 Python checks and one delayed-response Jest check failed. The Mill Creek case used Walla Walla. After implementation, the temporary CLI reported Dayton and 533 m. The final focused run passed 205 tests (receipt e0d5aac30e8c4ebfaabc7c5e10132343). It covered CLIGEN and regional ranking, E-OBS, the NoDb service and facade, Flask routes and rendered climate controls.
- Frontend lint passed. All 1,143 Jest and 9 Node tests passed with the matching browser-runtime dependencies. Candidate stubtest, test-stub completeness, ADR metadata, Usersum links, scoped documentation lint and broad exception enforcement passed. Observe-only quality reporting ran without radon. A shared option formatter replaces four HTML loops.
- Isolated wctl used the local Palouse beta 6 validation image, private scratch, hangman-browser-runtime and both provenance-checked parsers. Broad preflight passed. The full run stopped at the [previously recorded PRISM failure](../20261218_fork_active_source/tracker.md) because the installed native cli_revision rejects raw_tdmean_c. The first broad attempt also detected regenerated controller output during overlapping validation. See the PR for the isolated rerun. Full-suite qualification remains open.
