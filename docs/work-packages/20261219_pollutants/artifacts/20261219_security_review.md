# Pollutants security review

**Independent security gate passed on 19 December 2026.** All three implementation findings are resolved. See [final verification](#final-verification). Historical triage and superseded verdicts follow.

## Historical triage

**19 December 2026 UTC · POL-01 · High impact for production · Hold**

The package author prepared this triage from the [planning reviews](20261219_review.md) at `654815500b4d21a5c30a3289eb40cc30b7bbcbd6`. The offline exercise has no deployed attack surface. The proposed [integration](20261219_contract_decision.md) handles requests, prepared Git files, queued work and output queries. The [security gate](../../README.md#security-review-gate) requires a dedicated independent review of those changes. No production reviewer has signed off. Use the [security template](../../../prompt_templates/security_review_template.md) and separate [correctness template](../../../prompt_templates/correctness_review_template.md) at implementation review.

## Trust boundaries and open checks

Assume untrusted browser data, saved values, prepared files, filenames and report selectors. The authorized project, installed pair, trusted prepared controls, mapping and application-owned receipt establish scope. Keep existing authorization, CSRF, lease and queue topology. No new egress or secrets.

| ID | Priority and surface | Required evidence before release | State |
| --- | --- | --- | --- |
| S1 | High · Submission and worker | Direct requests for one and many rows, hostile shapes, wrong roles, stale leases, callback replay, queued changes and unsupported combinations. Prove no unauthorized mutation or cleanup. | Open |
| S2 | High · Prepared files | Real push and checkout, missing panel, changed ref, path collision with WQ, link escape, dirty data and protected controls. Prove committed coefficient edits succeed and an unexpected checkout cannot replace a valid generation. | Open |
| S3 | High · Report and map access | Exercise authorized parent, scenario and contrast reads including selected hill sources, unauthorized sibling and cross-project reads, cache separation, invalid scope, stale generations and parameterized filters. Use names with markup, quotes and Unicode. Require text-only display and no data leakage. | Open |
| S4 | Medium · Workload | Profile large panels and repeated queries against current request, Git and worker budgets. Verify rejection preserves the last accepted settings. | Open |

## Valid states and verdict

Verify the real reader and page with absent settings, empty disabled lists, unfinished disabled drafts, populated lists, read-only access, supported legacy selection, stale optional state and hostile inputs. Keep unrelated reports and controls usable. Test direct filesystem, persistence and query boundaries without mocks. Record the final implementation revision, independent reviewers, test artifacts, dispositions and post-fix confirmation here. Three high and one medium checks remain open. No risk acceptance or production release is proposed.

## Independent implementation review

**19 December 2026 UTC · POL-01 · High impact · Dedicated security review required**

Reviewer `security` examined `feature/wepp-pollutants` from contract checkpoint `5f78e0702` through `e2d677b8f` including the uncommitted application, controller and report changes present at 19:35–19:38 UTC. See the [contract](../../../schemas/wepp-pollutants-contract.md), [review history](20261219_review.md) and [tracker](../tracker.md). S1–S4 above identify areas to examine. The findings below distinguish confirmed issues from remaining qualification work.

Assume an authorized project user can supply arbitrary request data and propose edits through Bootstrap. The application controls installation, run root selection, protected controls and generation records. Authorization to modify the project does not establish which workflow owns its settings. Reads may race a new publication. Project absence, empty lists, incomplete disabled drafts, legacy settings, the initial Bootstrap checkout and prepared spatial histories are all valid states.

### Findings

| ID | Severity | Surface | Evidence and impact | Required action | State |
| --- | --- | --- | --- | --- | --- |
| SEC-01 | Medium | S1 · Omni write scope | `rq_engine/auth.py::_authorization_runid` resolves user ownership to the parent. At initial review the form made children read-only but the shared WEPP submission path accepted an explicit pollutant draft in a grouped child request. This violates the single global configuration within that project. | Reject explicit child edits before persistence or enqueue. Cover scenario, contrast and grouped batch routes. Retain ordinary inherited execution. | Resolved |
| SEC-02 | Medium | S3 · Stale results | `wepp_bp.report_wepp_results` suppressed links on upstream invalidation. Direct report, query and dashboard targets could still use the same old files through `pollutants.publication`. Geometry could then describe a different watershed. | Apply the freshness decision on reads including the second check before returning data. Preserve legitimate child results without independent timestamps. | Resolved |
| SEC-03 | Medium | S2 · Git checkout and auto-commit | `run_wepp_watershed_rq` switches to main before checking the selected panel against main. `wepp_rq_stage_finalize` auto-commits the whole managed tree before final generation verification. Unexpected edits after admission or a dirty panel outside the admitted input set can be included. | Reject unexpected checkout or pollutant changes before switching or auto-committing. Verify under the existing Git lock. Retain a valid checkout for prepared execution. | Resolved |

### Surface checks

- **Valid states and inputs.** The editor isolates malformed optional drafts. Server validation retains one-element arrays, checks keys, types and finite values and separates disabled drafts from effective inputs. Legacy inputs remain separate. The executor checks role availability. See SEC-01 for child scope.
- **Authorization and sessions.** WEPP routes retain JWT scope and run access checks. Flask reads use the existing run authorization decorator and report verification. No new cookie-based mutation or CSRF exemption. Scope and generation checks precede SQL. Parent, scenario and contrast file selection uses the approved run context.
- **Rendering and storage.** Jinja escaping and JSON encoding, DOM text nodes and bound DuckDB values keep user names separate from markup and query expressions. Field names, periods and statistics use fixed allowlists. New responses request private storage with caching disabled. No additional egress, secrets, CI permissions, dependencies or agent access.
- **Files, queues and locks.** The hook compares accepted Git trees with protected controls and validates common names and IDs. The runner uses a fixed basename, rejects links and aliases and verifies complete coverage. Git subprocesses use argument vectors. Staged input and publication identities are separate from browser values. No new queue type, Redis keyspace or TTL. See SEC-03 for finalization.
- **Recovery and observability.** Keep the previous committed spatial files until the owner confirms regeneration. Reject stale attempts and keep incomplete results unavailable. The comparable Forest artifacts are controls, HBP passes, generation records and interchange tables. The new inventory adds per-hill TOML, preparation and Omni publication records, and annual hill, annual channel and daily outlet Parquets. Use normal project tools for recovery and inspection. Live authenticated browsing, byte-identical archive/restore and production identity parity need evidence before release. No exemption proposed.

### Validation evidence

- Ran `wctl run-pytest --checkout "$PWD" --profile python -- tests/weppcloud/routes/test_pollutant_reports.py tests/weppcloud/bootstrap/test_pre_receive.py tests/nodb/test_pollutant_panel.py tests/wepp_runner/test_forest_runner.py -q` in the isolated checkout using the local validation image. 105 tests passed in 33.36 s. Concurrent implementation edits marked the checkout receipt `d786ad8e831a4fc0ae54d21c8e7965e6` as `source_changed`. Repeat against the final tree. Cases include actual Git pushes, a dirty and detached checkout, changed confirmation, real native passes, invalid aliases, altered Parquet keys, scalar draft types, quoted Unicode IDs and simulated 403 responses. The route test replaces authorization and publication discovery. It cannot establish live identity parity.
- **S4.** Timed five reads per projection against temporary DuckDB-generated Parquets for 2001–2030, 100 hills, 10,957 outlet days per ID. The first run used all 19 examples. The second added 81 distinct copies of the first tracer. Each query returned the expected row count. Median local milliseconds were 32.6 and 37.0 for one daily series, 25.7 and 32.1 for all constituent totals and 21.4 and 27.8 for one annual P90 hill map. The TOML payloads measured 2,453 and 14,755 bytes per hill against the existing 50 MiB hook limit. Parsing took 1.31 and 6.63 ms per file. Per-hill cost scales with both hills and panel length. These timings exclude network, authorization, Redis and worker contention. The host lacked Redis and emitted connection diagnostics.
- See the [tracker](../tracker.md) for package-level worker, RQ graph, frontend and documentation checks. Keep authentication, invalidation, dirty-input and archive tests separate from the numerical checks.

### Verdict and sign-off

**Initial gate failed. Hold release.** Three medium integrity findings, zero high and zero low. No accepted risk. The security reviewer requested changes on 19 December 2026. The package owner retains release responsibility. Recheck the implemented fixes and independent correctness evidence before closing.

### Post-fix review at 19:47 UTC

Reviewed through `7f694b7ae` and concurrent application edits in this worktree.

- **SEC-01 resolved.** `pollutants.resolve` checks the child directory for explicit payloads in both execution admission and synchronous saves. The batch-member scenario and contrast tests reject even an explicit disabled replacement while permitting inherited state. The mixed-source test exercised actual inherited coefficients.
- **SEC-03 resolved.** `pollutant_bootstrap.checkout_main` rechecks the admitted revisions, dirty state and watershed-only compatibility under the existing Git lock. Pipeline metadata reaches `check_autocommit`, which checks the ref, generated content and mapping inside the finalization lock. Tests used real Git histories, a simulated lock store, detached checkouts, concurrent edits and untracked and staged files.
- **SEC-02 partially resolved.** Geometry identity and content are checked on restored runs. The common read helper now checks the parent's RedisPrep timestamps. A remaining case allows stale scenario and contrast results when the parent run timestamp is removed. A direct helper probe used an otherwise current publication, parent land use at 30, climate and soils at 10 and watershed completion at 20. Parent, scenario and contrast all returned no data. Removing only the completion timestamp caused both child reads to return the old generation while the parent stayed invalid. WEPP admission removes that timestamp. Restrict the exception for timestamp-free Omni histories to the case where upstream build timestamps are absent too. Read those values within the existing error boundary and test both child kinds.
- Reran the report, Bootstrap, panel and NoDb workflow suites with the isolated Python profile. Receipt `8e85ff3b776847e193d68da652db1f0b` recorded concurrent source changes. 74 tests passed. The worker test used an unqualified RQ import path and failed before running the task. The path was subsequently qualified. Repeat in the final integration run.

**Recheck verdict.** Hold with one medium finding. No high or low findings.

### Final verification

**SEC-02 resolved at `a28942058`.** The child exception applies only when the parent has neither a completion timestamp nor any of the three upstream build timestamps. A Redis read failure withholds the result. The report and query both recheck the publication after reading it. Dashboard targets use the same decision.

The independent reviewer repeated the 19:47 UTC probe with a disposable Unix-socket Redis server and a fixed publication fixture. With no timestamp history, the fixture remained available to both child types. Upstream build timestamps without a completion withheld all three targets. A completion at 20 after all builds at 10 exposed the parent, scenario and contrast. Moving land use to 30 invalidated all three. Removing completion kept all three unavailable. Recording completion at 40 restored all three. No child Redis namespaces were needed.

Ran `python -B -m pytest tests/weppcloud/routes/test_pollutant_reports.py tests/nodb/test_pollutant_workflow.py::test_worker_round_trip -q` in the local validation environment. All 13 passed in 17.04 seconds, including the fresh worker with its qualified import.

**Security reviewer `security`, 19 December 2026 UTC. Gate passed.** Zero open high, medium or low findings. No risk exceptions requested. The security review covers the changes examined above. The package owner retains the independent correctness, artifact observability and deployment parity checks in the [tracker](../tracker.md).

### Catalog follow-up at 19:57 UTC

Reviewed the publication and retirement changes in `78942c645` in `forest.py`, `wepp.py` and `omni_forest.py`. The refresh request uses the existing run or child working directory and the fixed relative path `wepp/output/interchange`. Constituent labels and request selectors never supply a catalog path. The established catalog service retains scope and path checks, including initial catalog creation. Report and map availability still require a current application publication. No new security finding.

Ran the three targeted workflow tests in `tests/nodb/test_pollutant_workflow.py` for generation reuse and retirement, spatial Omni inheritance and mixed contrast publication, and switching to legacy WEPP. All three passed in 11.31 seconds. These temporary directories exercise synchronous catalog updates. They do not exercise a deployed asynchronous catalog worker.
