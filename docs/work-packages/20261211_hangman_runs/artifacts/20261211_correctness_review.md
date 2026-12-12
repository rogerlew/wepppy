# Correctness and user-experience review for Hangman AgFields

## Metadata

Independent science reviewer: Codex, 2026-12-11. Reviewed the WEPPpy working tree based on 86942717a and wepppyo3 4800a56. Scope includes Stage 3 crop-loop assignments, Stage 4 coefficient and HBP generation, and Concept 1, Concept 2 and Hybrid routing. The governing sections are [AgFields HBP routing and crop-loop PMET assignments](../../../schemas/pass-components-v3-contract.md#agfields-hbp-routing) and the [weighted accounting ADR](../../../adrs/ADR-0018-agfields-weighted-pass-accounting.md). The [261210 replay record](261210-replay.md) identifies the source and executable digests.

## User outcome

A user can assign one Kcb/RAWP pair per original mapped plant loop and generate a run that consumes it. Completion requires fresh field outputs and a published watershed result. A failed watershed retry has its own failure record and the previous published result remains available. A native arithmetic exception prevented acceptance of Concept 1.

## Failure-class coverage

| Consumer | Failure under review | Evidence and scope |
| --- | --- | --- |
| Stage 4 | Missing working-directory PMET table selects the original Penman method | Parsed management aliases and the generated table. A native single-field replay measured the ET and runoff response. |
| Concept 1 and Hybrid | Aggregated management can lose the original loop identity or match the first table row | Verified the synthesized H181 management against its staged table for the 0.5 Hybrid replay. The 0.5 and 0.95 H181 native probes both completed. |
| Concept 2 and Hybrid | Legacy sediment defect or HBP quantization can alter routed mass | 96 retained Hybrid parent Parquets each passed independent checks for negative sedcon_1 and clot. A distinct-source mode 2 example completed. Native revision 4800a56 adjusts concentration to the stored runoff and rejects a positive load at zero encoded volume. |
| Concept 1 parent 1246 | A text decoding failure obscured the executable failure | Captured exit 136 and SIGFPE in decomp.for line 787, OFE 13. The executable owner must resolve the underlying arithmetic failure. |

## Valid-state matrix

| Stored state | Required behavior | Evidence |
| --- | --- | --- |
| No assignments or explicitly cleared | Preserve historical sub-field ET and remove the field table on regeneration | Real write/clear test in tests/nodb/mods/test_ag_fields_wepp_runner.py |
| Populated mapped loops | Preserve the selected pair through stacking, aliasing and lookup | Same test reparses the staged file and validates native alias rows |
| Stored values become incomplete after remapping | Request coefficients for new loops before launching | Server-side validation rejects differing ID sets |
| Historical executable selection | Reject unsupported HBP before workers launch | Stage 4 legacy executable test |
| Missing mixed-background table or conflicting aliases | Refuse ambiguous native input | Preflight and merge checks in concept1_integration.py and pmet.py |
| Malformed or hostile request | Reject unknown IDs, NaN, out-of-range values and unauthorized mutations | Focused validation and route tests. Independent malformed-parent merge probes are recorded below. |

## User-reachable error policy

Incomplete assignments and unsupported executable selections are recoverable input errors. A generated alias without a coefficient is a preparation failure. An existing table with a bad count, malformed row or invalid background coefficient must fail before WEPP can fall back to another crop. A solver SIGFPE is an execution failure requiring the raw native diagnostic.

## Generated artifact evidence chain

| Stage | Evidence | Result |
| --- | --- | --- |
| User intent | Stage 3 card and controller tests | 23 Jest tests passed in the controller suite |
| Reloaded persisted state | NoDb assignment save/read implementation | Browser save, reload and rerun proof still outstanding in the deployed environment |
| Generated intermediate | Crop rotation fixture and H181 synthesized deck | Real management parsing confirmed the staged field aliases |
| Prepared executable input | Local hybrid-181-0.5/runs/p181.man and pmetpara.txt | Independent verify_deck call succeeded. Parent rows and field aliases shared the table. |
| Execution output | H181 HBP, 96 retained Hybrid parents, distinct-source watershed, two field sensitivity runs | Selected local replays succeeded. Full Hangman scheme results remain pending. |
| User-facing result | Historical outlet series and HTML exist | Fresh outlet comparison and production report retrieval remain outstanding |

Controlled sub-field 1 accumulated 614.35 mm runoff at Kcb 0.95 and 773.53 mm at 0.5 over 6,210 days, with RAWP fixed at 0.8. These values quantify the field response. The watershed effect still requires fresh outlet data. Direct execution evidence is under /home/workdir/hangman-field1, /home/workdir/hangman-prepared-project, /home/workdir/hangman-1246-261210 and /home/workdir/hangman-distinct-routing.

## Review checks

- Reviewed optional, populated, incomplete and legacy states separately from coefficient values and malformed inputs.
- Confirmed the focused candidate receipt 30948c21b21546b28e3a5e3d67e99d89 reports 145 tests passed and one skipped.
- Inspected native output and a mixed management directly. Broad pytest preflight did not start tests in the recorded attempt. Browser and archive validation remain open.

## Findings

| ID | Severity | Surface | Disposition |
| --- | --- | --- | --- |
| COR-01 | High | Native HBP mass | Fixed in 4800a56. Positive mass at zero encodable volume now fails. |
| COR-02 | Medium | Aliases and stale inputs | Candidate alias signature includes description and coefficients. Stage 4 hashes mapped management contents and Concept 1 hashes the field PMET table. |
| COR-03 | Medium | Malformed staged PMET | Resolved. Both source tables pass table_rows before merge. Independent merge probes rejected a bad count, three-column row, duplicate alias, nine-character alias, NaN, infinity, negative Kcb and RAWP above one. Each failure preserved the prior parent table bytes. Both 0.5 and 0.95 H181 staged decks passed verify_deck. |
| COR-04 | High | Hangman Concept 1 | Open. Parent 1246 fails in the native solver. Full scheme and outlet acceptance remain outstanding. |

## Verdict

Gate status **fail**. Release recommendation **hold**. One high finding remains open. The candidate demonstrates field coefficient propagation, native HBP routing in a small watershed, and successful isolated Hybrid parent replays. The actual-project and production acceptance criteria remain outstanding.

Reviewer sign-off: independent science review, Codex, 2026-12-11.

## Artifact observability gate

Retained inputs, manifests, HBP and Parquet outputs, raw native diagnostics and the historical reports provide local evidence. Production browser visibility, archive/restore round-trip, and published outlet comparisons for all three schemes remain unverified.

## Owner disposition, 2026-12-12

Roger accepted the completed investigation and took ownership of COR-04 for
post-campaign Forest qualification. Concept 2 and Hybrid now have paired
outlet evidence. The Concept 1 release hold still applies. See the
[scheme dispositions](../package.md#disposition-for-mariana-and-erin).
