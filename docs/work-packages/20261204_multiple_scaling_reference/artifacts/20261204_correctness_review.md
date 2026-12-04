# Correctness review and qualification

The two independent contract reviewers also inspected the implementation. The changes address their findings on station PAR publication, multipart duplicates, stale spatial mode, per-variable PRISM provenance, grid registration for exterior stations, breakpoint dry events, report labeling and read-only controls. The normative behavior is in [Multiple Scaling Reference Location](../../../schemas/climate-precipitation-scaling-contract.md#multiple-scaling-reference-location).

## Grand Lake upload

The [workflow test](test_live_workflow.py) uses live PRISM, an isolated Redis queue, upload route, RQ worker, persisted project, rendered climate controls and report, linked User Summary heading, prepared WEPP climate and native hillslope output. It substitutes the admission identity and temporary run lookup, skips the unrelated NOAA download and exercises one hillslope at −105.752°, 40.207°. Run it separately from suites that replace Redis with test doubles.

| Submitted reference | Reference longitude, latitude | Monthly precipitation factors | Three-year result |
| --- | --- | --- | --- |
| Watershed Centroid | −105.755°, 40.205° | 0.976 in April to 0.996 in June | WEPP completed |
| Climate File Location | −105.83°, 40.27° | 0.975 in July to 1.84 in April | WEPP completed, December had one temperature inversion repair |
| Invalid file longitude −205.83° | Rejected | Prior assignment retained | Prior metadata, uploaded file and hillslope climate retained |
| Omitted on retry | Watershed centroid | Same as first upload | Prepared climate and fresh water-balance output matched the first upload byte for byte |

RQ job IDs for the successful builds were `b77dc071-4da4-41da-b732-64bcdbdc09c3`, `c69aaf08-cf84-4410-8a0f-6fbca0b39be6` and `27b10bc6-99f3-4a85-9daa-bb70eb787932`. The prepared station climate SHA-256 was `8a66c785c8c89d9784b7fef1cfae95a947480b8a3cc5232a3e9dd7904e426dea`. The centroid climate digest was `675f061b2f532b6273b81191b0ccb19c88269e5b723daa6799816d6f8f7b5e54`. The two modes also produced different water-balance files. The original centroid sampler and writer at baseline `3ad0b3307` reproduced the same centroid digest and all 1,095 weather rows. Repeating the uploads with scalar precipitation set to 2.0 reproduced both original climate digests. The independent scalar belongs to the climate build router and is skipped during user-defined upload.

## Synthetic assignments and safeguards

The [initial probe](synthetic-results.md) compares equal, dry and wet references. Three-cell raster tests cover both writers and reference choices, two distinct months, zero reference and target normals, malformed sampling, and revision-pinned exterior acquisition. The repaired writer emits all thirteen fields for both the 6,000 mm dry-centroid storm and 60,000 mm near-zero-station storm. Both were replayed as a two-hour January event in the three-year WEPP fixture. Both hillslope runs completed and wrote water-balance files. Neither depth is a credible storm for this fixture.

The report presents extrema with month and hillslope, flags floors, repairs, dewpoint above Tmax and rounding loss, and retains all assignments. Strong off-site gradients warrant checking the header and record provenance. The centroid can produce an equally extreme multiplier in a dry month. One Colorado case and constructed inputs cannot calibrate a universal plausibility cutoff or establish which mode is more accurate at ungauged hillslopes.

## Validation

The isolated Python selection passed 700 tests. The independent live workflow passed with receipt `9f862607691441d59ec585568c6ffb8e`. The frontend suite passed 129 Jest suites (1,130 tests), its Node checks and lint. Climate/RQ stubtest and the native crate's 24 tests passed. The native Python 3.12 release module tested here has SHA-256 `45e8071962a54e11cfdd397c129fb4830964da69335bc313de24a1fca43d8212`.

The full repository run stopped after 8,193 passes and 275 skips at `tests/rq/test_batch_rq_delete_batch.py::test_delete_batch_rq_handles_missing_workspace` (receipt `b5b80937b3904733946acc8cfa1b58ea`). The assertion expects one catalog lock and observes two. It made the same observation when run alone on the unchanged parent checkout at `3ad0b3307`. The remainder of the full suite was untested under the requested first-failure gate.
