# Palouse multi-year WQ timing review

## Disposition

Beta 3 watershed routing advanced through storage slots after a common year, shifting the hillslope supply to later physical dates. Its daily hillslope PASS export also exposed synthetic records as month 13. The two defects affect different artifacts. Treat beta 3 event dates, outlet summaries and treatment rankings as superseded for mixed watersheds spanning a common-year boundary. The annual grain harvest and dated hillslope N/P ledgers are computed before routing and passed their independent checks.

Beta 4 regenerates all source hillslopes with the Gregorian policy. Its watershed checks each requested year and day. The paired Rust converter verifies the stored payload and omits common-year padding from physical-day tables. Legacy files retain their historical interpretation for inspection. Regenerate the parent from hillslopes, then each Agriculture child, summaries and interchange before comparing scenarios. Rewriting timestamps alone cannot recover a routed result. [Gregorian calendar decision](../../../adrs/ADR-0100-wepp-gregorian-execution-calendar.md)

## Date-by-date comparison

The retained Hangman trial covers January 2008 through December 2013. Each run has three contributing hillslopes and one perennial channel. For each physical date, sum surface runoff, subsurface export, tile flow and baseflow from the three decoded passes. Convert the channel report’s upstream runon depth and channel area to cubic meters and compare on the same date. The tolerance accounts for printing of depth and area. This compares incoming channel water, before channel infiltration, storage and routing. [Executable audit](audit_hbp_timing.py)

| Run or treatment key | Beta 3 mismatched days | Largest beta 3 daily difference (m³) | Beta 4 mismatched days |
| --- | ---: | ---: | ---: |
| parent | 1,336 | 937.03 | 0 |
| 82 | 1,321 | 1,134.00 | 0 |
| 201 | 1,351 | 1,133.61 | 0 |
| 203 | 1,348 | 1,125.43 | 0 |
| 211 | 1,344 | 1,132.93 | 0 |
| 212 | 1,364 | 1,135.93 | 0 |
| 213 | 1,354 | 1,149.87 | 0 |
| 221 | 1,342 | 1,123.04 | 0 |
| 222 | 1,332 | 1,121.89 | 0 |

All nine beta 3 runs first diverged on January 1, 2010. Some later days had equal flows despite selecting the wrong slot. Beta 3 exported 6,588 PASS rows per run, including twelve padding rows. Beta 4 exported 6,576 rows, one for each of 2,192 physical days on each of three hillslopes. The outlet retained its 31.66 ha contributing area.

A controlled comparison on the default Forest hydrology source held the physical hillslope outputs fixed. For treatment 211, total printed outlet sediment over six years changed from 30,069.57 kg with the sequential reader to 29,845.62 kg with date-checked routing. This difference shows why existing outlet totals also require regeneration. It is a simulation comparison, without field calibration.

## Field and operator scope

On December 3 UTC, the active WEPPcloud container on wepp1 had neither the beta 3 executable nor the Palouse preset. The named Hangman source project `mdobre-undimmed-cellulite` was saved with `wepp_260803`. The nine confirmed affected outputs are from the local qualification trial. Other hosts, external installations and user copies were outside this host check. Existing raw results were preserved.

The native fixtures cover two and three hillslopes, a real leap year at 2000 and a common century year at 2100. All eight treatment replays retained expected N/P harvest dates, paired application rates, complete daily ledgers and zero pasture chemistry outputs. Raw WQ chemistry remains available for analysis. [Follow-up for chemistry interchange](../../20261202_wepp_wq_output_interchange/package.md)

## Reproducing the release check

Run the committed audit with the paired wepppyo3 release against each parent or scenario `wepp/output` directory. Supply `--historical` for the preserved beta 3 outputs. The audit requires all three hillslope IDs and the complete calendar. The largest difference for any day in the nine final comparisons was 0.00072 m³. Routing beta 3 shards with the new watershed binary failed with the instruction to regenerate hillslopes.

The matched Linux pair was built from Forest `eb48e97e1` with WEPP-WQ `d9f509771`. The application startup check verified the Linux CPython 3.12 converter SHA-256 `ca0d9d4d72b5c3a80890bef1dd0c6a7b24a5e1488b641ff7b7c8186a8a4ecdde`. [Native timing fix](https://github.com/wepp-in-the-woods/wepp-forest/pull/5) · [Release artifacts](https://github.com/wepp-in-the-woods/wepp-forest/pull/6) · [Rust converter and release](https://github.com/wepp-in-the-woods/wepppyo3/pull/4)

The exact pair passed 1,836 native tests, 31 watchlist cases, both host and container smokes, and the WQ on/off and pesticide checks. The shared converter passed 135 Rust and 182 Python tests. The final WEPPpy parent and eight RQ Agriculture children reproduced the direct-run daily chemistry and outlet event text byte for byte. All nine finalized datasets contained 6,576 hillslope PASS rows and 2,192 daily channel and outlet records. All eight scenario jobs plus compilation and finalization finished. The Forest artifact merge is `3ad0fd36b`.

Post-vendor WEPPpy checks passed 73 focused tests. The broad run exposed a stale management source hash in the published Disturbed benchmark. Its fresh native replay passed 99 tests. All 768 native outputs, the 96 management files and the regenerated report matched the original bytes. The generated soil date comment accounted for the soil-file differences. [Disturbed comparison](20261202_disturbed_publication_parity.json)
