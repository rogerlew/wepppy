# Hangman investigation tracker

## Production evidence

Read-only inspection on wepp1 on 2026-12-11 UTC under `/geodata/wc1/runs/md/mdobre-undimmed-cellulite`. Sources were the run's `exceptions.log`, `rq.log`, scheme integration summaries and generated files. December 6 UTC corresponds to the evening of December 5 Pacific for all three outcomes.

| Scheme | December 6 UTC | Leaf job | Observation |
| --- | --- | --- | --- |
| Concept 1 | 01:17:47 | `afca5c15-d34e-4448-bcc5-8c65781c68c9` | Parent 1246 stopped in Python subprocess stdout decoding, byte 0xc2 at offset 14562. The July manifest records a decoding failure on the same parent. Matched historical runs now locate a native SIGFPE in residue decomposition. |
| Concept 2 | 03:07:04 | `13df626e-6454-4cf4-adcb-7f1373b7c2a7` | Completed with 6,576 sub-field sources and legacy ASCII PASS. The current outlet Parquet SHA-256 is `27fde430d581e07afb744fcf0ea6581c84f2246ac61904743f3c7f3ecd84aba9`. Mariana's report records byte equality with its prior snapshot and 45.1% less discharge volume than observed. |
| Hybrid | 05:13:54 | `ebd25901-4b8f-49b7-9452-03342d04dc34` | The weighted PASS combiner rejected a negative `sedcon_1` at logical row 3002 of `manifest/materialized_parent_pass/H181.pass.dat`. The logged value was `-0.000000000000000000000000000000000000000022931`. The published Hybrid manifest still describes July 29. |

The December Concept 2 manifest identifies `wepp_260803` for both executable roles. Its binary digests match the release sidecars, which declare HBP unsupported. The July Hybrid result used `wepp_260714` and different upstream runs. The December-input replay reproduced the exact H181 concentration and established its cause.

The production parent directory contains `wepp/runs/pmetpara.txt` dated December 4 with seven Kcb entries of 0.5 and one of 0.95 (developed moderate intensity). On inspection, `wepp/ag_fields/runs/pmetpara.txt` was absent. The missing field table selected the original Penman calculation. Controlled field outputs now show the response to explicit Kcb settings. The paired Concept 2 and Hybrid outlet results are recorded below.

## Progress and decisions

- [x] 2026-12-11 19:45 UTC. Matched the project from report links, preserved the two reports and identified the December leaf outcomes.
- [x] Trace coefficient inputs and file lookup for the historical hillslope executable.
- [x] Reproduce parent 181 and trace the first negative sediment load.
- [x] Capture the native outcome for parent 1246.
- [x] Recorded the field response, paired outlet results and scheme dispositions in package.md.

Use the per-attempt log for failure status. A successful July Hybrid manifest survived the failed December attempt.

2026-12-11 UTC. HBP implementation opened under the [contract decision](artifacts/20261211_contract_decision.md). The isolated H181 historical-input replay completed. The negative concentration was present in the December combiner input before any weighting.

2026-12-11 UTC. Reproduced the exact H181 input and traced the first negative load to particle redistribution at OFE 15. NSERL 2012.8 and 2024 source-statement replays reproduced the negative fraction at both precisions. [Evidence and limits](artifacts/h181-sediment-root-cause.md)

2026-12-11 UTC. The [implementation ExecPlan](prompts/completed/investigation.md) covers WEPPpy preflight, native HBP composition, paired release validation and Hangman replay. A separate agent owns the Forest producer fix.

2026-12-11 UTC. Confirmed the optional ET file lookup and a sub-field runoff response to Kcb. The retained Concept 1 parent 1246 raises SIGFPE in decomp.for line 787. H181 and 96 retained Hybrid decks completed with 261210. The crop-loop PMET contract checkpoint is 86942717a. The candidate native commit is 4800a56. See the [replay evidence](artifacts/261210-replay.md) for run scope and results.

The crop-loop editor and paired native release are implemented on docs/hangman-runs and fix/hangman-agfields. The 24 Stage 3 controller tests, save/clear API test, 13 OpenAPI contract tests and AgFields stubtest passed. Full calibration replays are running locally at Kcb 0.50 and 0.95 with RAWP 0.80. Production release is held on the Concept 1 residue-decomposition failure and pending outlet evidence.

The Forest default-branch fix passed the H181 replay over all 6,210 days. The matched parent 1246 replay still failed at decomp.for line 787. Both findings and binary identity are in the replay evidence.

### Mixed HBP minor versions

The 261210 watershed reader checks the common schema major and decodes each
shard's minor independently. The AgFields combiner now follows that rule.
Hangman parent 1 combines a minor-0 field with a minor-1 background. At the
manifest's zero background area, the result is minor 0. At a controlled 40%
background share, the output is minor 1. Both input orders passed native
readback over 6,210 days for Kcb 0.50 and 0.95. The paired full-project
replays restarted with the existing negative sediment hold.

Native revision `3d17a9df` passed all 120 interchange tests. A three-hillslope
mode 2 run using `wepp_261210` read 2.0 and 2.1 shards together, including
the mixed-source 2.1 parent, and produced fresh outlet event and loss files.
The deck and outputs are in /home/workdir/hangman-build-tmp/mode2.

## Final disposition and follow-up ownership

Closed 2026-12-12 on Roger’s acceptance of the investigation disposition. Roger owns COR-04 and subsequent release qualification. Retain the paired project directories. The two completed
schemes have fresh daily outlet files for element 4847 over 6,210 days,
2008–2024. At RAWP 0.80, lowering Kcb from 0.95 to 0.50 raised mean flow
from 1.82787 to 1.90060 m³/s for Concept 2 (+3.98%) and from 1.88718 to
1.98759 m³/s for Hybrid (+5.32%). Both comparisons use the same dates.

**Handoff record**

- The paired project roots are /home/workdir/hangman-prepared-project (0.50)
  and /home/workdir/hangman-project-k095 (0.95). Each completed scheme has
  wepp/ag_fields/watershed/{scheme}/output/interchange/ebe_pw0.parquet.
  The [package disposition](package.md) summarizes the evidence for Mariana
  and Erin. [PR 830](https://github.com/rogerlew/wepppy/pull/830) pairs
  the application with native commit 3d17a9df.
- Preserve the H181, H281 and H1246 regression decks for the campaign.
  H281 at Kcb 0.50 produced sedcon_1 = -1.2285361279516705e-22 on
  2022-06-13. H1246 at Kcb 0.95 raised SIGFPE. Forest commit da2ebd3d4
  removed the faulting divide. Verify both defects on retained decks with
  an identified campaign build. The Kcb 0.95 process continued after the
  Kcb 0.50 hold. Before another paired replay, verify one negative record
  stops both running scenarios.

**Roger’s follow-up after the campaign**

- Qualify the selected HBP hillslope/watershed executable pair and record
  binary digests and capability metadata. Regenerate Stage 4 and all three
  schemes at both Kcb settings on that build. Check raw sediment, weighted
  closure, outlet identity and daily series, and preservation of published
  outputs on a failed retry. Close COR-04 after Concept 1 completes.
- Finish the outstanding browser/download and archive/restore checks against
  the accepted artifacts, reconcile independent review findings as part of release qualification.
