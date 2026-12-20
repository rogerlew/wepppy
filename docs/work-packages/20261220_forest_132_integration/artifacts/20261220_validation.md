# Release integration evidence

## Distribution

The downloaded [Linux archive](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/download/wepp_forest_rs_261221/wepp_forest_rs_261221-x86_64-unknown-linux-gnu.tar.gz) matched SHA-256 `7ffea4922a8d03f3c04829d4a36c2f09fb3250f47c7719fa555bd1dd23e0271d` and the retained release copy. Compared all 14 extracted members byte for byte, including the two executable roles at 0755, both JSON files, the original notes, source notice and eight attribution files. Both roles passed `tools/check_wepp_binary_provenance.sh` and native capability checks.

The [approved notes revision 1.1](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/a0bfd60047d01c1cbd59eea0e55fb3c4263be058/release/wepp_forest_rs_261221_release_notes.md) reached wepp-in-the-woods/wepp-forest-rs main at `82bbb2c5fc41cb10baabd12dc972a381f5ede472`. Ancestry verified December 20 at 16:07:02 UTC. The minor release uses Markdown. General release-note and Markdown lint passed. The optional canonical scientific-report check requires a LaTeX report, which this release does not have. The [published release](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261221) links both editions. The six original asset IDs and digests did not change.

## Integration

The [runner tests](../../../../tests/wepp_runner/test_forest_runner.py) checked 365 and 366 days, hourly and daily routing, nullable storage, 23 default tables including the separate summary, and an external-pass Omni contrast. In the connected storm, the first outlet day exported 4,816.486706 kg. The exact trace attributed 4,816.457 kg to hill 1. A 20,000 kg threshold reduced that attribution to zero. All physical routing hashes stayed identical through off, exact, filtered and off again. The real catalog and interchange README gained and lost the annual file with the admitted control. An unexpected annual file was preserved. Changed, missing and malformed files withheld completion or attribution. The prior inventory test reconstructs the 261220 file set from the unchanged physical products. It does not rerun the retired binary.

A disposable worker-image replay used the release's `diagnostics/hillslopes/tile/multi` chemistry inputs on the two-hill pollutant fixture with a quiet management schedule. It produced 365 chemistry, 365 daily channel sediment and 365 pollutant outlet rows. The chemistry table matched after disabling pollutants. The replay used an isolated Redis server and a read-only candidate mount. No shared project was modified.

Tests exercised actual ZIP creation and restore, parent/child receipts, the rendered summary endpoint, selector template and public Help. Negative cases cover a changed selection, hostile URL, replaced source notice, disabled choice and stale results. Graph regeneration moved two line references only. The dependency graph still contains 156 edges.

## Environment

The installed development preset lacked Comrak, parser provenance and a matching browser tree. An ephemeral Compose override used the existing `wfr130check-weppcloud:latest` image. The read-only runtime from `wepppy-palouse-fallow-till-qa` passed lockfile and Chromium checks. No live service remount. Record qualified test runs separately from preflight. The checks below cover development only.

The runner and UI selection passed an initial 82 tests. The expanded 751-test pass had one skip. The next selection passed 1,014 with three skips (receipt `e363f712618d41d9bf855d8839fb26b2`). These are overlapping runs. A two-case check with disposable Redis passed pytest but the source guard detected regenerated quality telemetry. Discard that receipt and repeat on frozen sources.

Frontend lint and all 1,167 Jest tests and 11 Node tests passed in the isolated image with the matching browser dependencies. Host Jest also passed but Node ESM could not resolve jsdom from the donor path. The image mounted the dependencies at the normal path. Stubtest passed for interchange documentation after declaring the existing companion list. Test stub checks passed. The changed broad-exception gate passed after correcting an existing line reference. The quality report highlighted growth in existing route and test files. Radon was unavailable.
