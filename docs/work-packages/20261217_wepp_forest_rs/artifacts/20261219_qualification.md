# WEPP-Forest 1.2.1 application qualification, December 19 UTC

**Historical candidate results.** See the [subsequent Forest deployment](20261219_forest_development.md) for the installed pair, current controls and live checks.

**Hold selection and publication.** The task checkout contains a candidate and running integration code. The existing WEPP Exec and Builder inventory excludes it. Both Palouse defaults and all 24 beta files remain unchanged. No live deployment or remote ref changed. The operator excluded native soil-loss rasters on December 19. Native queues omit that job, and the loss resource returns 404 even when an old raster remains.

## Provenance

The WEPPpy base is 8801193413fe034ec9ee430e3aa456751b39b06b including #854. Merge 7a977c0ba preserves the reviewed plan through 8e219dd16cacfe284026b2d828b03a29dce4755c. Contract 2c626fe0b precedes bundle 7bfbec682, implementation d9918ef42 and eaff2b14c and remediation 292feb043. See the [reviewed decisions](20261217_contract_decision.md), [release contract](../../../schemas/forest-native-contract.md), [WRT-01](../../../adrs/ADR-0183-forest-prepared-workload.md) and [review dispositions](20261219_implementation_reviews.md).

The [public tag](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261219) resolves to 5caef8c1a6fa13eed8de04fd29de578a890eb79a, ancestor of Forest #20 at ed4c4779eb63c1e8ded61b7debd0d4f094f7741d. Rechecked the published SHA256SUMS and all five downloads, exact Linux extraction and final validation.release_notes. Both roles matched capabilities --json and the provenance gates.

| Asset | SHA-256 |
| --- | --- |
| Linux x86-64 archive | b9d07e5fe8e6c17b242e1d241452afe3ed27a96fd75f48c87a87fa17bf2eca24 |
| Each role | fc8bf9b4b3bdd4b60fe52c89c1eeb4f74aae9a545658a862bb60aac8a6908406 |
| Watershed JSON | a1d0a52ae0a6f540ebb0128df0dc9431ce7ea63ab5da3de8d89ba290e04c2004 |
| Hill JSON | 21a2ff9a381491a14e193f72451af9a152c9f3f181d86b81fb771b1f4628325c |
| Operator notes | 34a289c5d009b2d6a2b5c254b03d22f0c445c550f46787d2bb470caa0e69d1e3 |
| Public PDF only | a57068bb3eb02a3cf0b5eeec5c698e5aee765316311c59f661cf7d9829f639f8 |

Under wepp_runner/bin/candidates/wepp_forest_rs_261219 the archive contains wepp_forest_rs_261219 and wepp_forest_rs_261219_hill (0755), their two .json sidecars, wepp_forest_rs_261219_release_notes.md, CITATION.cff, DEPENDENCIES.txt, LICENSE, NOTICE, docs/attribution.md and third_party/openwepp/{Apache-2.0.txt,LICENSE,NOTICE}. No PDF copy. wepp and latest, 261207, 261210 and the beta pairs remain available.

The CI image a90e1ffd0769f58a6d180c104db10ddc5b993ec910d35083968d9da7b3e61417 loaded wepppyo3 3a8cd83dad2941ed29f6b175832a7bbd2c74e8be at /opt/vendor/wepppyo3/release/linux/py312/wepppyo3/wepp_interchange/wepp_interchange_rust.so with SHA-256 6c12fb0679f34551933e45ef4fcc94258deaad5f2da725f652f6feb7c3e7f023. Startup passed. The only service bind was the task checkout. Read-only consumer probes as 1000:993 and 1002:130 each found 22 of 22 original files in the full and directory scans on all three controls, with 402 fields and 281 units. PyArrow and DuckDB row counts agreed, including empty tables. The physical WAT reader and ash provenance binding passed. Network-disabled reader probes logged expected Redis refusal. This only exercises the ash input boundary.

## Physics and reporting

Use the tag's examples/run-files and examples/delicate-game, plus tests/fixtures/channel-runon. The [executable regression](../../../../tests/wepp_runner/test_forest_runner.py) assembles year 1, one hill, metric, 80 mm on Julian day 1, MC4 parabolic channel, 600 s and no constant channel inflow. For the leap storm follow the management edits in Forest tests/parquet.rs and interval_average source sampling. Daily runs omit optional interval-only channel sediment. Preserve the entire simulation and compare unrounded Parquet values.

| Control | Rows | Day 1 outlet sediment (kg) | Whole period sediment (kg) | Whole period discharge volume (m³) |
| --- | ---: | ---: | ---: | ---: |
| 1.2.0 on same hourly deck | 365 | 6263.243014742341 | 6263.243014742341 | 8570.038516126573 |
| 1.2.1 hourly | 365 | 4816.4867058240525 | 4816.4867058240525 | 8570.03836735338 |
| 1.2.1 leap 2000 | 366 | 5059.604941379301 | 5059.604941379301 | 8512.559163013198 |
| 1.2.1 daily | 365 | 16276.744571395811 | 16276.744571395811 | 3465.422266952989 |

The largest absolute hourly version changes are day 1 sediment (−1446.756309 kg) and day 2 volume (about −0.219574 m³). Day 1 outlet volumes are 3596.38720703125 and 3596.60546875 m³. H1 PASS volume is 3398.627685546875 m³ and terminal physical Q is 36.666465759277344 mm in 1.2.1. The five-minute estimate 1.8048204051730015 m³/s and pass peak 0.9311699423385065 m³/s remain distinct from the routed peak, which changed from 0.9852708578109741 to 2.3596363067626953 m³/s. Forest's docs/work-packages/20261218_hydrograph_routing/package.md records 4254.397 kg at an intermediate routing step. The released model also reconstructs within-hour timing. The approved operator notes and released replay agree. No WEPPpy adjustment. Leap February 29 and October 1 rollover, eligible dry zero with null start, and all 365 ineligible daily peaks null passed.

Each connected control matched the direct release on all 22 native Parquets, H1.hbp, H.reporting.json and interchange_version.json. A one-contributor DSS subset in separate scratch matched the unchanged full TotalWatSed3 byte for byte. Four-hill failure control recorded H1 and H3 failed, H2 and H4 succeeded and no publication. The 261210 Fortran hill smoke completed years 1–3.

## Queue and NoDb evidence

Private Compose project wp-rs121-2919, isolated Redis and PostgreSQL, UID 1000 GID 993 and umask 0022. Disposable synthetic subcatchment 11 maps to hill 1 and channel 14. The test substitutes the candidate inventory in process and routes child jobs to a private queue. It uses Wepp.parse_inputs, detached reload, direct NoDb control generation from staged physical data, a real no-prep parent and nine children via SimpleWorker. It disables optional GeoPackage export and outgoing notifications. Each tree finished and Wepp.has_run returned true. Inspected get_wepppy_rq_job_info and individual job metadata. WRT-01 recorded one prepared year and hill, 0.05 seconds per hillslope-year and a 43,200 second watershed budget. The graph allows concurrent branches. Separate runner trials actually overlapped aggregation and routing.

| Disposable project | Parent job | Evidence |
| --- | --- | --- |
| wfr-307a4daeee80 | 9f4fe712-53b8-47d5-bcd5-663cac13b4dc | Single OFE, 25 files |
| wfr-9dd66d1b18b6 | c5749116-ac10-4c07-8504-ebb0254baf36 | Three OFEs, 25 files |
| wfr-53a4e85e2776 | fb0a456b-81af-4f26-8873-629537b912fd | Palouse single OFE, 26 files and budget CSV |
| wfr-8e1bbb33b1c2 | 5df36ed5-7a40-4529-b6e3-6e5457da48c0 | Palouse three OFEs, 26 files and budget CSV |

[Inventory and row counts](20261219_inventory.json) include the two additional return-period tables. All 102 native files and both generated CSVs matched the independently invoked public pair byte for byte on copied input decks. Scratch tar extraction preserved member bytes including application state. This checks ordinary tar, leaving the WEPPcloud archive and restore workflow open. Watershed-only parents c3df883d-ebbf-4460-9820-747186e5d694 and 7d834a8b-83ac-4d03-a1db-0721afcd96dd each finished with four children on forked RQ workers after direct hill and aggregation prerequisites.

Independent daily aggregation for both partial water years used OFE area weighting for P, Dp and Ep + Es + Er, terminal Q and terminal latqcc scaled by terminal area share. Maximum absolute error across ten measurements each was 0 mm (single) and 1.14 × 10⁻¹³ mm (three OFEs). First partial-year Q was 36.666465759277344 and 21.482107162475586 mm respectively. Three-OFE day one outlet sediment was 0.045825441493981496 kg.

Palouse treatment 82 used synthetic soil and geometry and both real preset snapshots. Six complete fluxes per hill in kg/ha follow the contract order. Single OFE gave 0.27591028, 4.81577197, 0.35264006, 0.05474747, 19.24255623 and 0.00801494. Three OFEs gave 1.44142495, 1.99756914, 0.31557642, 0.24368720, 7.98176009 and 0.00768647. A separate hand-authored 2005–2007 deck staged the six defaults through WeppWq and returned 1,095 rows and 14 columns. That local exploratory fixture is separate from the reproducible preset probes.

An earlier single-OFE job failed after loss publication on absent SUBWTA.ARC. The completion job stayed deferred and has_run was false. The pinned grid writer also needs H<ID>.plot.dat, absent in Forest 1.2.1. Following the operator decision, the successful reruns excluded that grid. The route regression confirms preservation and non-serving of stale rasters.

## Reproduce safely

Use a fresh private CI stack with only this checkout mounted. Follow the [reader pin procedure](../../20261218_wepppyo3_forest_pin/artifacts/reproduce.md) for preflight, database preparation and image setup. No application switch enables the candidate. The [queue probe](20261219_queue_probe.py) replaces inventory and queue selection only inside its test process. Use a unique disposable project name and no production volumes. Provide a container-local writable /wc1/runs/wf, /wc1/logs and /wc1/query-engine-coordination for the service account. The service used here had no /wc1 mount. Run from the WEPPpy root.

~~~bash
set -e
pkg=docs/work-packages/20261217_wepp_forest_rs/artifacts
forest=/home/workdir/wepp-forest-rs-release-121
rev=ed4c4779eb63c1e8ded61b7debd0d4f094f7741d
assets=/home/workdir/wepp-forest-rs-verify-121/target/public
release=wepp_forest_rs_261219
pair=wepp_runner/bin/candidates/$release
(cd "$assets" && sha256sum -c SHA256SUMS)
git -C "$forest" merge-base --is-ancestor 5caef8c1a6fa13eed8de04fd29de578a890eb79a "$rev"
tools/check_wepp_binary_provenance.sh "$pair/$release" "$pair/${release}_hill" wepp_runner/bin/wepp_261210{,_hill}
tools/smoke_wepp_binary_host.sh wepp_runner/bin/wepp_261210_hill
ctl=(wctl --project-dir "$PWD" --compose-file docker/docker-compose.test.yml)
m=diagnostics/hillslopes/forest/mofe_coefficient_ownership
git -C "$forest" archive "$rev:$m" p11.man p11.slp p11.sol |
  "${ctl[@]}" exec -T weppcloud bash -c 'mkdir /tmp/mofe && tar xf - -C /tmp/mofe && touch /tmp/test-forest-121'
for option in '' --watershed-only
do
  "${ctl[@]}" exec -T weppcloud bash -c "umask 0022 && PYTHONPATH=/workdir/wepppy /opt/venv/bin/python -u - $option" < "$pkg/20261219_queue_probe.py"
done
~~~

Copy each fresh PROJECT/wepp directory from the disposable container into separate scratch directories before cleanup. Extract the verified Linux tarball separately. Run the [comparison](20261219_compare.py) with arguments consisting of a fresh writable evidence directory, path to the extracted watershed executable and each copied wepp directory renamed to its unique run ID. The script uses the hill companion for the batch. Repeated worker IDs, timestamps, application state hashes and return-period metadata may differ. Require byte identity for direct and queued native files within a replay. Use the pinned Forest docs/work-packages/20261218_native_reporting/consumers.py on original outputs for the independent catalog and ash probe.

## Gates and remaining work

The [focused test list](20261219_tests.sh) passed 1,520 tests with one skip and 27 warnings. The watershed pass fixture lacks pass_pw0. The broad gate wctl run-pytest tests --maxfail=1 stopped after 453 passed, 29 skipped and 99 deselected at tests/disturbed/test_matrix_contracts.py::test_published_report_sources_and_content_are_current_or_reviewed. Reproduced on the base test, metadata and all tracked input bytes extracted with git show at 880119341. Two additional unreviewed deltas are disturbed_land_soil_lookup.csv and extended_land_soil_lookup.csv. No change to the unrelated publication record. The rest of the broad suite remains unverified.

Frontend gates ran via the isolated service in wepppy/weppcloud/static-src after the host wrapper found no Jest. npm run lint, 130 suites with 1,144 Jest tests and nine Node tests passed. The lint script covers controllers_js. RQ graph regeneration changed source locations, including pre-existing fork/archive offsets. Checked 154 edges. Updated allowlist line references only for unchanged broad handlers. No new exemptions or expiry changes.

Next, qualify real project preparation, both page selectors, submission leases, parent/child management changes, geometry and 2006 soils, optional inputs and both deletion settings. Validate real DSS and WaTAR exports, detailed and mixed WQ measures and full dashboard coverage. Exercise concurrent production identities, hard interruption, partial publication recovery, allowed replacement of known owned outputs, archive service, browser downloads, retry and restoration. Current candidate refuses occupied outputs, previous watershed results and existing diagnostic destinations. It cannot yet perform normal no-prep reruns. Occupied interchange migration requires a separate verified source copy. Verify both engines' attempt status through failed and successful late jobs. Legacy loss-only fallback remains for historical projects. Confirm real geospatial exports. Keep Rust SWAT, weighted AgFields, unsupported modes and soil-loss rasters unavailable. See the [open tracker](../tracker.md).

Rollback consists of keeping discovery closed, withholding the local commits or reverting the application changes in reverse order before removing the staged bundle. Preserve all legacy roles, stored graphs, working directories, logs and published results. No database migration, publication, push or deployment is part of this work.

Final checks at 292feb043 passed both provenance paths, test stubs, stubtest for eight modules, ADR metadata, changed exception enforcement and the generated queue graph. The retained queue probe was rerun with both options after the inventory run. These are separate replays. The second run's full no-prep parents e93bc768, 7bf7946a, 373dea61 and c6df82b3 and watershed-only parents 69fe8c5d and 57deec0c all finished. The inventory table above refers to the first set of IDs only.

## Verification after the last review

Commit e8518bf5b addresses the alias, migration and completion findings. The isolated service passed 231 affected tests with five warnings across the runner, migration runner, pipeline, both submission routes, versioning, binary policy and interchange route tests. All six queue probes finished again. Parent prefixes were 70c9b569, b69365e1, b2b3bb15, af4049b4, 74fb1e94 and 0f56281a in probe order. All four full no-prep receipt hashes match the inventory above. Direct comparison and scratch archive byte checks passed again. With wepp_261210 selected, the three-year legacy smoke inputs and outputs copied into a fresh 0.cfg project migrated into six hill Parquets plus TotalWatSed3, documentation and manifest. All original regular output hashes survived and force on the occupied target was refused.

RQ graph and changed-exception gates passed again. The 38 authored or updated Markdown files passed doc-lint. The two vendor Markdown files are preserved verbatim. The published DEPENDENCIES.txt has upstream whitespace at lines 18071 and 18115. The diff check passes outside the unmodified release archive. The full workspace gate and the 1,520-test result above refer to 292feb043. No release sign-off.

Separate vendor lint passed the operator notes and reported five relative links in docs/attribution.md whose targets are absent from the published archive. All five target files exist in the merged Forest source at ed4c4779e. Resolve them against the [upstream source tree](https://github.com/wepp-in-the-woods/wepp-forest-rs/tree/ed4c4779eb63c1e8ded61b7debd0d4f094f7741d). Preserve the archive bytes. The task checkout matches the extracted Linux bundle.
