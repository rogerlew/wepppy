# Blackwood correctness and user experience review

Independent read-only reviewer contract_science, 2026-12-18 06:22 UTC. Codex recorded the disposition for fix/blackwood-outcrop-selection after checkpoint 12c9a8e4a. Approved for local verification. No blocking findings. The reviewer independently checked 381 and 591 decisions through all stages and inspected 381 management, soil and PMET. The initial parent-off control followed a parent-enabled build. Codex subsequently verified independent first builds with no prior origins, documented in [validation](validation.md#generated-inputs).

## Outcome and shared assumption

[Assignment boundary](../../../ui-docs/contracts/armored-bare.md#assignment-boundary) governs this change. A second mapped class vote could override selected Bare even with a soil majority. The same classifier handles whole hillslopes and separate flow elements. Both now use verified soil coverage. Explicit and Single choices retain their effective test. No other gate consumed joint. Landuse edits and global mapping still record explicit choices. Soils completion still owns reconciliation and reversal. The form reads summary reasons, while the route and completion trigger use the enabled flag. None require the added fields.

## State and failure coverage

| Project state | Expected result | Evidence |
| --- | --- | --- |
| Never used or absent preference | Remain off | Legacy preference test and independent disabled build |
| Empty land use or missing base profile | No automatic choice | No borrowed or ambiguous targets test |
| Populated, including sparse cover | Honor selection and require soil majority | Threshold, disjoint, missing-pixel, mixed and sibling tests |
| Legacy result and origins | Read old outcome, replace at rebuild | Archived 625 records and repeat comparison |
| Edited or disabled | Preserve explicit choices, reverse automatic ones | User edits and disabled comparisons |
| Misaligned or absent required grid | Explicit alignment or raster read failure | Gridded sources test |
| Bad provenance or ambiguous target | Reject before publication | Provenance and target tests |
| Failed writer or concurrent edit | Roll back owned publication, reject stale changes | Rollback, failed attempt and same-key tests |

Expected ineligibility leaves the selection intact. Missing required data, ambiguous targets and stale input remain exceptional under Build and spatial prerequisites and Project records and recovery. No new exception policy or attack surface. Required target checks can now reach more eligible units.

## Evidence and limits

The [manual comparison](validation.md) follows the enabled choice through reloaded state, landuse and soils Parquet, generated files, prepared inputs and actual model passes. The focused tests exercise archive restoration, rendered control, admission and worker locks. A previous result remains distinguishable from pending or failed attempts. Project paths and archive scope are unchanged. No new report or export. Live browser access, production download, queue execution, release and scientific adoption remain unqualified. Highest claim is local validation.
