# Channel critical shear tracker

## Timeline and decisions

2026-12-15 16:51 UTC — Operator approved a public browser calculator, the Storm Event Analyzer presentation, a new-tab link and retention of the source and static workbook. [Decision](artifacts/20261215_contract_decision.md) and [ExecPlan](prompts/completed/implementation.md) prepared. Both independent reviews passed. Incorporated both clarifications.

## Verification

Track checkpoint ancestry, regression failures and passes, browser captures, CSV and workbook comparisons, correctness and security reviews. The main risks are slope units, stale downloads and accidental project changes. No deployment requested.

2026-12-15 16:53 UTC — Contract checkpoint `30744b3cb8359eb17216b97a53fd2a2370c7a8ce` precedes implementation. The new route test failed on the absent contextual link as expected.

2026-12-15 17:01 UTC — Browser readback verified the diagram, all 126 table cells, CSV and workbook. Corrected one rounding tie at slope 0.03 and increased dark theme contrast. The results below refer to the settled implementation.

## Local qualification on 2026-12-15

The ancestor check passed for `30744b3cb8359eb17216b97a53fd2a2370c7a8ce` and `72a610c626021b7c7572863ac7841053be147f68`. [Correctness and visual checks](artifacts/20261215_correctness_review.md) and [security review](artifacts/20261215_security_review.md) passed. Scoped qualification only. Integration, publication and deployment remain separate.

- 437 Python tests passed across public utilities, Pure controls, Usersum routes and template wiring. Isolated wctl receipt `9e1d56db1c474936a292b64e3dbcc9c3` had no source drift.
- Frontend lint, direct ESLint of both modules, 1,141 Jest tests and nine Node tests passed. Installed the locked frontend dependencies in this worktree using npm ci with --legacy-peer-deps.
- Both Playwright cases in `static-src/tests/smoke/channel-critical-shear.spec.js` passed against a local prefixed Flask mount. Run with SMOKE_BASE_URL pointing to a server exposing /weppcloud and wctl run-npm smoke -- tests/smoke/channel-critical-shear.spec.js. No credentials required.
- ADR metadata, Usersum link check, changed-file broad exception check and scoped Markdown lint passed.
- The default development image lacked Comrak. Used the existing wepppy-palouse-beta6-validation:local image through a test-only Compose override, hangman-browser-runtime browser assets and both provenance-checked parsers. Broad preflight passed in `581ebc2ed7b041a0844caac9c89480e9`. The full command was wctl run-pytest with those runtime inputs and `-- tests --maxfail=1`. Receipt `fb0f2da46c584a798185153945202045`.
- Repository-wide qualification remains open. The full suite stopped after 359 passes, 27 skips and 99 deselections at `tests/climates/test_prism_temperature_ordering.py::test_historic_dewpoint_floor_uses_repaired_minimum`. The installed `wepppyo3.climate.cli_revision` rejected `raw_tdmean_c`. The [same failure predates this change](../20261213_project_rq_workers/artifacts/validation.md#runtime-and-repository-suite). Climate sources and tests are unchanged.

2026-12-15 17:05 UTC — Closed local calculator implementation with the independent reviews resolved. The validation image needs a compatible WEPPpyo3 build for repository-wide climate testing.
