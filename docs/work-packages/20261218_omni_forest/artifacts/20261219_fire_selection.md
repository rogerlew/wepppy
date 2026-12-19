# Selection and fire qualification on Forest

December 19 UTC. The one-off Compose worker ran the task checkout with the installed Forest 1.2.2 pair and the running worker's read-only Python extension mount, UID 1000, GID 993, umask 0022. Each coordinator and its children used a disposable project-specific queue.

## Selections

On wrs-omnie95d03f773 the user-defined hillslope group contained TOPAZ 21. The watershed used the Agriculture 82 H1 and baseline H2 and H3. Coordinator 27fb111a-b071-4891-807e-c3e992b370fc launched one contrast leaf 5cbb880d-a4d1-42a8-9577-2d2ddef125b1. Repeat 25b06417-161f-4c9d-bdeb-e266e5d3e497 enqueued zero leaves. Uploading the geographic polygon of TOPAZ 21 with the same ordered pair selected exactly the same passes. Both polygon submissions reused the result with zero leaves and the status was up_to_date.

The stream-order builder rejected the same three-hill Palouse fixture during WBT re-delineation because the outlet was outside the pruned stream. This occurred before native contrast admission.

## Disturbed 9002, 70 hills and 41 years

On wrs-omni3c40894b75 the undisturbed baseline discharged 17.4670164 tonnes of sediment per year. Uniform low fire produced 62.6552158 tonnes/yr in its own routed loss table. Leaf 8e6f7aba-caa0-423b-b335-934f015ed9da ran successfully. Requesting an additional undisturbed scenario on that unburned baseline failed the existing base-SBS requirement. Removing that invalid selection retained the completed uniform-low child for the dependent mulch submission.

On a second copy, wrs-omni78ce923221, soil burn severity came from an uploaded Rattlesnake raster. The active child copy matched the source and the persisted SBS dependency signature at SHA-256 ae47292c64b0410ee987b38d0925f445ab5ef971c869bbc8bf924123b015b7c6. Leaf 237009c4-b5ac-4d7d-aadd-57fd3f145306 produced 25.7492878 tonnes/yr. On repeat, coordinator 7167923a-b1e3-4a5e-bb11-0aed71685aba enqueued summary and finalization only. The persisted scenario run state recorded dependency_unchanged.

The stream-order builder on wrs-omni3c40894b75 partitioned 70 hills into eight slots. Coordinator 331e999a-e21d-47fc-963d-ab90ec058f21 scheduled IDs 3 through 7 only. All five watersheds completed. In slot order they used 6, 14, 12, 6 and 2 treated hills. For each of 350 deck entries, read back the selected HBP, WEPP ID, TOPAZ sidecar and merged landuse class. All agreed, all five statuses were current and the report returned 55 rows. The unchanged coordinator 026a1fc0-0d89-492b-a36e-dc5b580acece finished without children in 0.30 s.

Mulch leaf 2ac0b7c6-f8b3-4d7e-92a2-756a58f3c7b8 bound to the uniform-low child. Its one hillslope batch and one watershed reduced annual sediment discharge to 57.7191035 tonnes/yr. Summary compilation failed while independent stream-order contrasts were routing. The saved query catalog contained a zero-byte chan.out.parquet with a truncated-footer diagnostic under the Forest writer’s private `.interchange-*` directory. Loading it raised TypeError on schema_error. A regression reproduced the failure with the persisted entry. Excluding native staging at the catalog boundary also recovers existing catalog reads. Coordinator 3df8c6bb-b56a-4441-949e-fe4142a4615c and repeat 5a46b579-c9bc-49b6-b37b-4476b230fa2c completed summaries and finalization with zero model leaves.

On wrs-omni82cb658487 the burned baseline discharged 25.7492878 tonnes/yr. The undisturbed, uniform moderate and uniform high native scenarios discharged 17.4670164, 138.5333856 and 1456.8922700 tonnes/yr respectively. The undisturbed generation provided the source for the prescribed-fire and thinning submissions.

Prescribed fire produced 45.5044481 tonnes/yr. An invalid 65/95 thinning lookup was rejected. Correcting it to the offered 65/93 choice queued only thinning leaf 5606aba9-3125-4f7a-adec-d61b7cf9593a. All 70 HBP files were present and annual outlet sediment was 28.1947665 tonnes/yr. Both summary compilation and finalization succeeded. The next coordinator cd5e4df1-7a92-4243-beba-43667549c7ec enqueued no model jobs. Read back 66 outlet records, 420 hillslope summaries and 174 channel summaries across the baseline and five alternatives.

## Fortran control

On wrs-omniabe541f03a, wepp_261010 ran 73 hills and 100 years on the burned baseline and the undisturbed scenario. The original fixture had only one retained hill pass. On the copy, regenerated the complete baseline, preserved its incompatible partial interchange separately, then ran hillslope interchange, TotalWatSed3, water balance and watershed interchange from the completed Fortran files. Read back 2,666,325 pass rows, 36,525 daily rows, 73 hill losses, 31 channel losses and 11 outlet summary records.

Scenario leaf 8de60ddd-db38-419f-9051-71dcdfb443a2 and group contrast leaf ebebdcf2-6286-4876-af6a-7cd64baab93d ran the Fortran executable. TOPAZ 102 took the undisturbed treatment. Baseline, undisturbed and mixed sediment discharge were 1705.9, 25.3 and 1718.0 tonnes/yr respectively. The contrast positional deck read .pass.dat files and the parent report contained 11 rows. Legacy return-period postprocessing logged its existing 60 s missing TotalWatSed3 diagnostic for the contrast. During the first repeat the recovered baseline lacked its RedisPrep watershed timestamp. The legacy coordinator scheduled a rerun. After checking the completed baseline tables, recorded the watershed timestamp using RedisPrep.

After the recovered snapshot was bound, Fortran coordinator 79953f7a-6cd2-4824-a6b8-d8e984c7022e returned with zero children in 0.34 s. The contrast status was up_to_date.

## Cost and regression checks

Four stream-order leaves ran concurrently on Forest. The five leaves took 241–282 s each. Their private wepp directories contained 48.2–48.5 MB each, 13 routed Parquet tables and zero HBP copies. The 70-hill control and 41-year records stayed in their original source directories. The thinning watershed process recorded a resident high-water mark of 859,240 KiB. One-second samples during its last two minutes observed up to 44,396,969 apparent bytes in native staging.

The isolated wctl suite covering query context, activation and catalog refresh passed all 109 tests after the repair. The saved-catalog regression failed on the observed schema_error before the change. An additional stubtest of wepppy.query_engine.catalog reported seven existing CatalogEntry dataclass constructor and match_args stub discrepancies. Its runtime fields, initializer and stub were unchanged.
