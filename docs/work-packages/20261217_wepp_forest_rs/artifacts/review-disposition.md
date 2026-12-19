# Independent scaffold review and dispositions

**2026-12-18 01:10–01:16 UTC** · Reviewed WEPPpy `b2b0f0ed00063becdfb9beb9ea40ea3cb058f2f0`. Four read-only agents reviewed the [package](../package.md), [plan](../prompts/completed/implementation.md) and [readiness findings](readiness.md). Codex checked source references, repeated the native probes and consolidated overlapping findings below. The letters identify the reviewers.

| ID | Independent reviewer | Focus |
| --- | --- | --- |
| N | `nodb_review` | NoDb, runner, admission and RQ |
| F | `native_review` | Forest and native reporting |
| S | `security_review` | Trust, containment and execution |
| Q | `qa_review` | Reproducibility, acceptance and recovery |

All findings were accepted. **Corrected** means the diagnostic instructions were changed and replayed. **Open** means a verified gap or missing safeguard is now assigned to an implementation milestone. The review did not approve contracts, production code, vendoring or deployment.

## Corrected diagnostics

| ID | Priority and reviewers | Evidence and disposition |
| --- | --- | --- |
| D1 | Medium S, Q | The old probe only displayed hashes and assumed the newer source was local. Verify the archive, both executables and pinned library before use. Fetch the exact source into isolated storage, stage tests and initializers, check lock digest and module origin. |
| D2 | Medium Q, F | The old probe swallowed failures and only scanned IDs. Each invocation now uses a fresh output copy, checks the writer, mapping, marker and both catalog paths, and exits nonzero on failure. Separate the exact diagnostic from milestone 2 qualification. |

Both revised probes exited 1 as expected. The packaged pin failed to decode HBP 2.2. The source build returned 365 days. Both failed on original water balance and TotalWatSed3 input. The source tests passed 23 Rust and 7 Python cases. See [repeatable steps](readiness.md#repeat-the-local-probes).

## Open implementation gates

Paths refer to the WEPPpy review revision unless explicitly labeled Forest `f672459` or wepppyo3 `fd01cc0`. M1–M5 refer to [Plan of work](../prompts/completed/implementation.md#plan-of-work). The tracker assigns owners by milestone.

| ID | Priority and reviewers | Evidence and accepted gate |
| --- | --- | --- |
| R1 | High N, S | `tools/check_wepp_binary_provenance.sh:97` and `wepp_runner/wepp_runner.py:626` rejected both verified roles. M1 and M3 require a reviewed Rust rule, independent role checks and retained Fortran protections. |
| R2 | High N, S | `wepppy/weppcloud/bootstrap/pre_receive.py:136` protects only `.run`. Forest `src/runfile.rs:28` accepts paths without enforcing project scope. M1 and M3 require hook and worker validation or exclusion of Rust no-prep. |
| R3 | High N, S | `wepppy/rq/watershed_timeout.py:23` uses positional `pw0.run`. M1 must address bounded no-prep workload validation before enqueue under WRT-01. Test competing controls and actual timeout metadata. |
| R4 | High N | `wepppy/nodb/wepp_binary_policy.py:11` can bypass selection checks. M4 must validate the effective choice before destructive work and prove both Builder and live schema freshness while keeping the page usable. |
| R5 | High N, F | `wepppy/nodb/core/wepp_prep_service.py:101` and `wepppy/rq/wepp_rq_stage_prep.py:178` precede optional file refresh. M3 binds final values and checks Forest `src/channel.rs:1060` and `src/runfile.rs:309` constraints, including the reproduced 300-second rejection. |
| R6 | Medium S, N | Forest `src/main.rs:105` checks five WQ variables. `Wepp.has_phosphorus` can see a settings file even when loss fields are null. M1 and M3 separate WQ, ordinary phosphorus and inherited settings. |
| R7 | High N, S, F | `wepppy/rq/wepp_rq.py:652` bypasses the facade. `wepp_rq_pipeline.py:187–323` allows overlap. Forest `src/interchange/mod.rs:47` extends via hard links after exact manifest comparison. M4 tests both launchers, stale attempts, interruption and stale text cleanup. |
| R8 | Medium N | wepppyo3 `swat_utils/src/swat_utils.rs:792` selects ASCII passes. M1 and M4 require separate SWAT disposition and tests with both deletion settings, HBP alone and stale ASCII. |
| R9 | High F | `wepppy/query_engine/activate.py:423–497` returned schemas for 0/20 tables on full scan versus 20/20 on subset. M2 requires field parity and a real query on untouched output. |
| R10 | High F | `wepppy/query_engine/activate.py:383` can call `remove_incompatible_interchange` before text conversion. M4 requires preservation and recovery tests for missing, malformed, incompatible and incomplete datasets. |
| R11 | High Q, N | `Wepp.clean` resets project directories and `Wepp.has_run` accepts a loss path. M1, M4 and M5 require visible failed attempts, accurate status after late failure, normal downloads and byte-preserving archive restoration. Both reviews must reject missing evidence. |
| R12 | Medium F, Q | Forest `src/continuous/parquet.rs:63,124` emits a peak table with nullable estimates. M5 distinguishes absent estimates from zero and checks leap dates, water-year rollover and separate peaks using Forest `tests/parquet.rs:154`. |

## Verdict

Planning review complete. Keep the integration on hold. The next decision is the supported mode matrix and contract checkpoint. Retest each open row against the implementation and link evidence here before closure. The [correctness](20261217_correctness_review.md) and [security](20261217_security_review.md) implementation reviews remain pending.
