# Tracker

2026-11-30 UTC. Completed the producer and maintenance changes and verified the RQ stages, real Parquet reports, receipt replay and finalizer behavior.

## Implementation

The RQ wrapper now relies on the converter's existing durable subtree request. TotWatSed requests its own file. Managed batch runs request full reconciliation at completion. Return-period staging and direct loading retain their Roads and readonly checks. The two output entries request refresh after writes. Roads and Culvert keep their discoverability guarantee with one bounded metadata-only retry.

The worker retains receipts and backs off on a competing revision. Its attempt may finish while indexing remains pending. Strict validation runs against the winning revision before acknowledgment. Project replacement and invalid inputs preserve their existing errors.

## Review and handoff

See the [correctness review](artifacts/20261130_correctness_review.md) for the incident scope, test boundaries, rollback and release gate.

On 2026-11-30 UTC the isolated candidate passed all 192 focused tests (zero skipped), including the RQ race with real Redis, both finalizer outcomes and readonly loading with the catalog absent. WCTL receipt ID: `6bc32802e12440a9b51b301c018b056f`. Python image ID: `sha256:27f3c409f45318dff99756cd854b7a03395f406da82c26dd3c0b6f9efbd4135b`. The isolated test profile supplied Redis 7.4.12. The pre-existing browser preparation test now connects its fork-readiness authorization check to the same disposable Redis as the rest of its fixture.

Candidate stub consistency, query-engine activation stubtest, broad-exception enforcement, Markdown checks, patch secret scan and whitespace checks passed.

The first complete preflight ran the broad suite and stopped after 341 passes on the PRISM `raw_tdmean_c` binding signature. The same test failed on unchanged b2aed0679 (baseline receipt `5ec5fbb205db4af084f0d766ea19ca1f`). The retry mounts the read-only py312 climate binding from the paired c42f58f native revision recorded by the PRISM sidecar retirement package. Broad-suite runtime image ID: `sha256:dcaf680cbf0557620ad54b946c770510d12f2fcc68347f1e9aad8897d1a44672`.

Broad validation used the pinned WEPPpyo3 interchange binary b236ab0e (SHA-256 `9c16555afa70595c3a4031eb8bab94a1cdc6a7ea23637f40aff6120ab83520f9`). The first 258 modules ran to completion before a debris-flow fixture rejected the test image's symlinked WhiteboxTools path after 4,440 passes. The same node failed on unchanged master, receipt `95962a5751624019a64a80459916c0cd`. Remaining modules run from that failing file with the executable mounted read-only at a regular path through the existing `STALEY_WBT_EXECUTABLE` setting.

The static RQ extractor generated the same 154 semantic edges on base and candidate. Regeneration updates eight source locations, including five pre-existing stale references. The generated graph drift check passes.

The resumed broad suite passed the original WhiteboxTools fixture and 245 other tests, then stopped at the production M3 workflow. It constructs its binary path from the WhiteboxTools Python wrapper and its pinned-file check rejects the image's symlink. The identical M3 node failed on unchanged master with the same runtime and error. Candidate receipt `9009202d7fda42d78ebe584b012e5db1`, baseline receipt `107d3efd18d943ae9cc25fe865f411e9`. Full-suite acceptance remains open. Resolving the M3 runtime path is separate from the catalog change.

Next action is source review and a separately authorized deployment canary. Exercise overlapping post-processing on a disposable managed run, read the produced Parquet files, and verify that the final catalog lists the exact files after pending receipts clear.

Final pinned-runtime verification after graph regeneration: all 192 focused tests passed, zero skipped, 28.99 seconds. WCTL receipt `f8ec5a59b73e45648a19b5e08e2a3ce9`. The final staged files passed the deployment repository's secret scanner.
