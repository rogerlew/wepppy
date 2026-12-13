# Pure control render test tracker

[Package](package.md) · [ExecPlan](prompts/completed/implementation.md)

## Task board

- [x] Establish the original inventory and resolve three stale expectations separately.
- [x] Extract the template families and check all selectors and assertions.
- [x] Exercise the fixture consumers and confirm broad prerequisites.
- [x] Record the repository-wide result.
- [x] Record validation limits and check the package links.

## Decisions and progress

2026-12-13 23:16 UTC. Keep one pytest entry point. CI selects four cases by name in `tests/ci_browser_runtime.py`. Disturbed panel, PowerUser onboarding and postfire report tests import `jinja_env`. Keep the cached environment for read-only cases and fresh environments for mutation. Explicit imports keep case ownership visible and group execution by template family. New cases need an import in the entry file, as documented in [tests/AGENTS.md](../../../tests/AGENTS.md#test-taxonomy).

2026-12-13 23:18 UTC. The original suite at `d475f7cc2` passed 313 cases and failed three. Commit `373361c5c` had made the Palouse card public. The [Interfaces policy](../../schemas/project-creation-policy.md#interfaces) and route test require public discovery and gated creation. Commit `2aae6ae03` checks the eleventh badge, public image, notice and absence of launch controls for missing and empty visibility. All 316 cases then passed in 37.70 seconds.

2026-12-13 23:22 UTC. Commit `0da735b37` extracts ten template families plus the shared environment. The repository analyzer measured 4,725 source lines originally, 4,739 after policy alignment and 198 in the final entry point. The largest extracted file has 564 source lines. Maximum function length fell from 159 to 120. The explicit imports add lines across the suite.

## Validation evidence

The focused runs used `wepppy-comrak-validation:local` through a Compose image override. The installed default image lacked comrak. Using the same image for the original, policy correction and extraction isolates the code change.

Compare the results of `wctl run-pytest --profile python -- tests/weppcloud/routes/test_pure_controls_render.py -q -rA` by passing each log through the following pipeline. All three sorted inventories have the same digest. Sorting preserves duplicate lines.

    grep -E '^(PASSED|FAILED) ' "$log" | cut -d' ' -f2- | LC_ALL=C sort | sha256sum
    9b923803b5f684edb4c2c9b613542b832cbd160749d4553ba63b3acb1508223c

Compared with `2aae6ae03`, the Python syntax trees retain 164 test names and signatures, every decorator and 1,095 assertion statements matched by test. Each case function has one explicit import. The `routes` marker remains on the collection module.

The five fixture definitions and the template smoke list match the reference syntax trees. Two additional assertions in the header fixture bring the suite total to 1,097. The final render run passed all 316 cases in 37.73 seconds with five warnings, the same warning count as the reference.

| Local wctl receipt | Result |
| --- | --- |
| `a834b7f452d04236a1683bb6029ea295` | Original suite with three stale expectations |
| `b09507019a7f4d848219af85d4d2ff30` | Corrected single-file reference |
| `a072f3783e2a4bd882b965f30134f9f2` | Final render suite |
| `ced54880b1d94c42abddb819e6fb6ff1` | Broad prerequisites ready |
| `b4540aff3c0d44c6acfff9f37996cc35` | 91 related cases passed in 24.22 seconds |

2026-12-13 23:24 UTC. The related run included the four CI selectors, seven reordered mutation and read-only cases, and all cases in the Disturbed panel (22), PowerUser onboarding (21), postfire report (26) and Interfaces route (11) modules. The eleven render cases overlap the focused run. Both `wctl check-test-stubs` and the candidate-local `python tools/check_stubs.py` passed.

The comrak image lacked joserfc for database preflight. A second image lacked Node. The related and broad runs used the existing `wepppy-palouse-beta6-validation:local` image through `WCTL_COMPOSE_FILE_EXTRAS`. The broad run also used [worktree test options](../../../tools/wctl2/docs/worktree-tests.md) for private scratch space, `--runtime-root /home/workdir/hangman-browser-runtime` and the shape and GeoParquet executables with verified provenance under `/tmp/wepppy-comrak-parsers.0qeS3pwN`. These are local validation assets.

## Repository-wide result

2026-12-13 23:26 UTC. The full `wctl run-pytest` invocation with `tests --maxfail=1` stopped after 359 passes, 27 skips and 99 deselections. Receipt `bb3db67693874e3ea88723eb821296e7` records the failure. Running only `tests/climates/test_prism_temperature_ordering.py::test_historic_dewpoint_floor_uses_repaired_minimum` reproduced the same error without collecting the route tests (receipt `1f9831d4c9564600b7631ac6d93a29db`). The installed native `wepppyo3.climate.cli_revision` rejects the `raw_tdmean_c` keyword. The [earlier task panel run](../20261208_task_panels/tracker.md) also recorded this failure. The native runtime and climate tests remain unchanged.

Local acceptance covers the render suite and its consumers. A full green run still requires a compatible climate binding. Scoped documentation lint and whitespace checks passed.
