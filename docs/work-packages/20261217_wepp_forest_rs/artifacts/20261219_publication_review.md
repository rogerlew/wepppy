# Forest publication and execution cost review

December 19 UTC. Local WEPPpy task branch through eabb68956. Deployment remains held at f08d09da6. The live job was neither restarted nor marked successful.

## Why opaque-fleet failed

The Rust batch published 159 hills for parent 1a7636c8-6333-4ed3-abcb-d1a824b5c053. Worker dc7587c0-1d29-4f59-a675-80481ae738e8 failed in WEPPpy after publication. The first mismatch occurred on WEPP ID 20, year 52, Julian day 247, simulation day 18874. Both records describe the same event. The original volume was 0.009191642515361309 m³ and the binary volume was 0.009191643000000001 m³. Scaling the Parquet peak of 2.5532340320448082e-06 m³/s by stored volume divided by original volume gives the binary peak of 2.553234166666667e-06 m³/s. See Forest 5caef8c1, src/continuous/hbp.rs lines 219–285.

The application had incorrectly required exact equality. Commit 606e2ee69 removed the decoder, Parquet row iteration and daily comparison. Forest retains ownership of numerical semantics. WEPPpy checks the pass filenames and layout, receipt, manifest, table metadata and hashes. The receipt digest remains independently checked. New generations retain regular file identities with device, inode, size, mtime and ctime in nanoseconds. Changed or missing identity records fall back to content checks. This assumes reliable filesystem change times. Destructive retirement still rechecks contents. Commit 4b5be4ae7 extends reuse to already checked inputs after resolving their targets and removes duplicate executable and shared input hashing.

To reproduce the publication check read-only, load each p<ID>.run.toml from the original deck with tomllib into a dictionary keyed by p<ID>. Call wepp_runner.wepp_rs_runner._published with the original output path, tuple(range(1, 160)) and those controls. Disable ParquetFile.iter_batches and count digest calls. Serialize the result with dataclasses.asdict and JSON, restore ids as a tuple, and call Generation.verify on that same output. The observed generation was 73239e8c47a28125413b6660e56797a6ffb616650fdcf0971fe95b6cd8e87d5d. Publication took 8.93 s, hashing 167 distinct large files once each for 1,929,066,425 bytes. The recheck took 7.4 ms with one receipt hash. No Python traversal of the 5,807,316 pass rows. These are single observations on that filesystem.

## Independent reviews

Three reviewers inspected the WEPPpy branch and the pinned Rust source. Native findings below are source observations and estimates. No Rust edits or new native timing claims.

- **Batch serialization**. In src/continuous/parquet.rs lines 17–34 and parquet/batch.rs lines 385–430, a full 16,384-observation buffer waits for every preceding hill to retire. Four daily rows or more fill the buffer within 4,096 days. The seven-year control missed this. The 100-year case has 36,524 days. Evaluate bounded per-hill staging with ordered merge. Preserve deterministic order, bounded memory and failure cleanup. A paired 16-hill check took 98.211 s with progress and 97.409 s quiet, averaging 1.152 and 1.138 CPU cores.
- **Hillslope hot loops**. src/continuous/mod.rs line 2624 recalculates header diameters daily. Check texture changes before caching. src/continuous/hbp.rs lines 90–159 allocates a vector for each state entry. Reuse buffers while retaining CRCs. src/continuous/wq/report.rs lines 348–370 repeats selection work. parquet/batch.rs constructs event JSON before the quiet check in Monitor::emit.
- **Watershed**. src/pass_store.rs lines 142–154, 198–204 and 230–235 stores and reloads hourly weights. src/channel_interval.rs lines 153–158 uses explicit masses when interval rows exist. A 24-double array per hill-day amounts to 1,115,004,672 bytes each way at this scale. Check the 2.1 fallback and dry days before removing 2.2 storage. The vendored openWEPP HBP payload_validator.rs lines 750–784 and 914–969 reads and discards individual state values. Evaluate a checked byte-span skip while preserving dimensions, uniqueness, lengths and representation checks.
- **TotalWatSed3**. src/interchange/reporting/scan.rs lines 14–35 and 67–159 repeatedly resolves columns per row. Project needed columns and bind typed arrays per batch. The standalone before and after source hashes are required by docs/run-files/v1/reporting.md.
- **WEPPpy queue**. Three legacy stages still enqueue for full runs. They now check the attempt without scanning model files. Removing these jobs would require updating the four dependency graphs. Commit eabb68956 checks routed files and summary at the return-period consumer, reuses one report for both exports and generates documentation once after the join. Native consumers no longer poll stable file sizes.

## Verification

Run in the isolated test service with PYTHONPATH set to the checkout root.

~~~bash
python -m pytest tests/wepp_runner tests/wepp/reports/test_return_periods*.py \
  tests/nodb/test_{wepp_clean,wepp_run_service,wepp_prep_service,palouse_project}.py \
  tests/rq/test_wepp_rq_pipeline.py tests/rq/test_wepp_rq_stage_post.py -q
~~~

209 passed. New tests reject row decoding and duplicate hashing, detect same-size edits after mtime restoration, read older generations and reject changed routing before TSV export. The six-year form-wepp deck matched all 29 prior native files with both the runner and direct CLI.

Repeated the [isolated queue procedure](20261219_qualification.md#queue-and-nodb-evidence) in wp-fdev121-4183. Full no-prep parents df76b3b3, 0a18af2d, 617bf5e0 and ffb16744 covered single and multiple OFEs and both Palouse presets. Watershed-only parents c3d27ba0 and 3aeddff8 used existing hills. All 46 child jobs finished. Each project produced both TSVs and interchange documentation. The [direct comparison](20261219_compare.py) with progress flags omitted matched every native output, both chemistry CSVs and the archived project files after extraction.
