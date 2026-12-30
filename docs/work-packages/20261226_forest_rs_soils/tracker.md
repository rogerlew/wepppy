# Forest-RS soils tracker

27 December 2026 UTC · [WEPPpy PR 897](https://github.com/rogerlew/wepppy/pull/897) · [Package](package.md)

| Decision | Outcome |
| --- | --- |
| Initial [contract](../../schemas/forest-rs-soil-producer-contract.md) | 755b596ad following two independent reviews |
| Editable specialization amendment | 8393c9b88 following operator direction and two [rechecks](artifacts/20261226_contract_decision.md) |
| wepppyo3 | [PR 10](https://github.com/wepp-in-the-woods/wepppyo3/pull/10) merged as 8e83eea. [Remote receipt](artifacts/native-receipt.json). Four Rust tests, strict Clippy and two Python release tests passed. |
| Forest-RS | 962f6446 on feat/forest-rs-soils. The same resolver reads YAML directly and exports V7778. 722 passed and five ignored. |
| Verification | [Source, stack, timing and full-history results](artifacts/evidence.md). All 121 profiles and 1,465 stacks matched. Two complete hill histories matched in both modes. |
| High-impact security review | [All three local findings resolved](artifacts/security.md). Check the actual deployment identity before release. |
| Independent correctness review | [Review](artifacts/correctness.md). Preserve an absent specialization in a stack. Resolve the parent soil path before reading clone metadata. Both issues have regression tests. |

## Validation and limitations

WEPPpy used the checkout's code with the development Python 3.12 environment, a private native import package, isolated scratch and a disposable loopback Redis. The full affected controller run covered Disturbed, soil preparation, single inputs, MOFE, treatments, saved controls and Forest execution. It passed 668 tests with 24 skipped. The final targeted run passed 124 tests after review.

```bash
python -m pytest -q tests/soils/test_forest_rs.py tests/nodb/mods/disturbed/test_modify_soils_mofe.py tests/nodb/mods/test_treatments_build.py tests/wepp_runner/test_forest_runner.py tests/nodb/test_kslast_map.py tests/nodb/test_wepp_multi_ofe_management_propagation.py
python -m pytest -q tests/disturbed --run-disturbed-matrix
```

Use the [private build instructions](artifacts/evidence.md) first. The [96-case legacy Disturbed matrix](artifacts/matrix.md) reproduced all 768 published outputs and the report with the reference runtime. The native candidate has its own archived profile and replay evidence. The isolated wctl domain and broad pytest preflights could not start tests. The container lacked the two verified parser binaries and comrak. The borrowed browser manifest differed. No shared checkout or running service was updated to work around those issues. Run the complete container gates again with a prepared image and matched manifests before release.

During development, an initial local suite needed its LFS database fixtures and Redis. An overlapping run imported an earlier version of the adapter before its caller changed. The subsequent clean runs use the complete code. The exception inventory retains the same three soil pool handlers with corrected line numbers. The worktree stubtest passed from a neutral directory with the candidate on PYTHONPATH.

## PR 897 preset registration

The [first CI baseline](https://github.com/rogerlew/wepppy/actions/runs/52036974039) stopped in a climate route because every named preset requires an explicit snapshot policy. Missing disturbed-rs blocked resolution for all presets. Register it with the same durable overrides as disturbed-mofe. A regression checks that snapshots preserve the producer, management mapping, KSFlag, frost and binary selection.

The isolated development environment passed 140 tests across test_project_config_preset_snapshot.py, test_project_config_serialization.py, test_locale_capability_authority.py and test_forest_rs.py. All 29 tests in tests/microservices/test_rq_engine_climate_routes.py passed with the pinned python-multipart and comrak-ext packages in a private import directory.

## Development installation

The Linux py312 package in wepppyo3 main adds only forest_soils.so to the previously pinned release. The [native build record](https://github.com/wepp-in-the-woods/wepppyo3/blob/8e83eea091051caedfb6b0086d48fc987e27c0ff/docs/release-provenance.md) records the source, compiler and commands. Its SHA-256 is 1ddb374e5a5bb3aa960c9a3d8087e8e8f8d73bb7930ce88f18f51a9b60481c74.

The host Python 3.12.3 environment imports from the local wepppyo3 release. Forest development has a separate py312 mount. Only the new module was added in each location. Fresh Python 3.12.16 processes in weppcloud, rq-engine and rq-worker loaded identical bytes and executed both API 1 functions. A survey example yielded 70% rock by mass and a base-profile example retained its first 330 mm horizon in weppcloud. The installed host module passed 31 tests across the native release, soil adapter and Disturbed MOFE suites with the private Forest-RS companion.

## Next decision

The development extension is available. Production and CI images keep their prior dependency pins. Forest-RS 962f6446 remains a local companion build. Qualify that executable, the paired image dependencies and live jobs before enabling the preset in a release. Leave scientific adoption and additional calibration for a separate decision.

## December 28 survey bottom check

[ADR-0194](../../adrs/ADR-0194-forest-survey-bottom-conductivity.md)
applies one rule to generated Forest-RS survey bases. Use the selected
conductivity converted to mm/h when a restriction exists, including zero.
Use 0.10 mm/h only when the index is absent. There is no new run setting.
This supersedes footer parity with the legacy writer for new survey bases.
Use the pinned revisions for the December 26 comparisons.

Run the [boundary check](artifacts/check_bottom.py) from the WEPPpy
worktree with the native API 1 installed and a local Forest-RS exporter.

```bash
export PYTHONPATH="$PWD"
export TEST_FOREST_SOIL_EXPORTER=/workdir/wepp-forest-rs/target/release/wepp-forest-rs
py=/workdir/wepppy/.venv/bin/python
"$py" -B docs/work-packages/20261226_forest_rs_soils/artifacts/check_bottom.py \
    "$TEST_FOREST_SOIL_EXPORTER" /wc1/runs/gr/graceful-ratification \
    /wc1/runs/wa/warming-championship
"$py" -m pytest -q tests/soils tests/nodb/mods/disturbed/test_modify_soils_mofe.py
```

In scratch copies of both survey caches, 94 Blackwood and 27 Cedar
sources retained the same profile bodies. Three canned profiles stayed
unchanged. The 92 Blackwood and 26 Cedar survey bases each passed a
two-OFE Disturbed preparation with surface conductivity 60 mm/h.
Read back all 118 prepared YAML and V7778 pairs and verify their digest
bindings. The fallback applied to 41 Blackwood and 26 Cedar source keys.
These counts include unused source keys. They are not basin area weights.

Five of the six new cases failed with the previous writer. All 14
serialization tests passed under the isolated Python profile. The source
and export tests verify input propagation only. No watershed performance
claim follows from the D7a1 survey run, whose fallback was 0.01 mm/h.

The host soil and Disturbed MOFE tests gave 307 passes and five skips
with one unrelated raster failure. After restoring and checksum-checking
the two Tenerife Git LFS rasters, all 29 Tenerife, serialization and
Forest-RS tests passed on rerun. The broad wctl container could not
start tests without browser dependencies, both parser binaries and
provenance, and comrak. No installation, deployment or model rerun.

## R7 survey and climate preparation

The offline producer in `wepppy/soils/forest_rs/evidence.py` consumes the
R6 survey contract from Forest-RS 4af937c4. Load the digest-checked national
catalog once per build using the qualified API 2 module, acquire complete
MUKEY batches from the trusted v2 service, resolve them and stage a v2 base
with its evidence receipt. Use a fresh generation directory. Verify both
digests before publication. Never stage review results. Existing API 1,
treatment mutation, NoDb and the V7778 path stay in place.

`wepppy/climates/observed_reconstruction.py` prepares daily humidity
and slices a selected ERA5-Land donor into local standard days. Inputs
are prepared Arrow tables. PRISM VPD requires explicit Pa or hPa.
Acquisition, terrain sampling, NoDb, publication, preset selection and
installed capabilities remain subsequent work. Neither helper selects
a project default. Roll back by discarding the isolated generation.

### R7 results · 29 December 2026

Retain the largest eligible mineral component even when another excluded
component has an equal or larger share. Preserve the adjacent
`*.soil.evidence.json` with the staged base. Its `base_sha256` binds the
soil file. For each OFE follow `footprints[].leader` to the selected MUKEY,
then `units[MUKEY].leader` to its COKEY. Each component retains its
representative share, material, exclusions and donor decisions. Relative
size alone never blocks staging. Forest-RS R7 includes a receipt reader
and an Alaska 49524 example with a 5% leader and three larger or equal
excluded alternatives. The example reproduces from the saved survey
decisions and rejects a mismatched base.

The 182-key comparison agreed with direct survey evidence, including both
basin inventories. The national build used wepppyo3 5cc9973. Its decisions
reproduced byte for byte with reversed donor partition order. Keep actual
unresolved mixtures in review.

Isolated wctl checks at de5221cff used a private Redis and scratch runtime.
The focused selection passed 451 with 6 skipped (receipt
`7cb9461475784554ac14b75e295ca181`). The broad check with the qualified
extension mounted read-only passed 14,916 with 585 skipped and 1,154
deselected (receipt `ff77069989ab4f8499b798d3561a9987`). Both source
fingerprint checks passed. The native module is uninstalled.

## R9 verification · 29 December 2026

Executed the [paired qualification plan](prompts/active/implementation.md#r9--qualified-project-inputs)
on feat/r9-forest-inputs. Integrated the approved GW8 development runner
with the R7 survey work. See [input ownership and recovery](artifacts/r9.md),
[the key ledger](artifacts/disturbed-oss-v1.json) and
[the manual checks](../../../tests/nodb/test_forest_inputs.py).

The two-year fixture compares gridMET, Daymet and PRISM bindings under daily
and hourly reconstruction, each with one common cell and with a distinct
hill cell. All use the same CLIGEN station and burn 17. For the distributed
contrast both air extrema move together by 0.5 °C. A pilot changed only
Tmax, putting a nonzero daily range on a flat donor. CLIGEN correctly
rejected that combination. The historical channel fixture also failed
because of its restrictive footer. Use the existing GW8 channel producer
for new recharge decks.

Read the single active project receipt before interpreting any output.
A changed admission, damaged generation or an unresolved component requires
correction before rebuilding. Keep the ability to inspect the earlier
evidence. No deployed generator, preset, queued production job or release
inventory changed. R10 still needs a qualified release, source acquisition
through Builder and supported APIs, land-use reconciliation, regular database
and report integration, project lifecycle and representative regional checks.

The six-test manual gate passed using the full frozen catalog
(42a3bffbc649481f899cafd1c5f42fe6). The supplementary run used
Cedar 793 geometry with five admitted synthetic soil assignments. Changing
one unit to 61829 failed before publication. Stale admissions, cancellation,
a wrong sidecar digest and an altered climate were rejected. Identical
inputs reproduced the effective files, pass and routed output hashes.
The full selected domains passed 1,691 tests with 52 skipped
(cd7b640ff0bd498cb790ce391df7417c). Both source fingerprint checks passed.
A previous run overlapped source edits and was discarded. The two NoDb API
stubs and the test-stub completeness check passed in the isolated runtime.

### R9 final regression · 30 December 2026

The isolated broad run at `17ba3f4c3` passed with 14,935 passed, 577 skipped,
1,154 deselected and 31,415 warnings in 2,324.08 seconds. Receipt
`b0344c3ecd394c908e85167d4838e58e` reports no source or runtime changes.
Use `wctl run-pytest tests --maxfail=1` in the prepared runtime. Run broad
preflights serially in one checkout. A concurrent preflight invalidated
the preceding run by rebuilding the generated controller bundle. Changing
only the build timestamps reproduced both file hashes. The broad profile
omits the manual fixture mounts. Retain the separate six-test receipt above.

The separate Forest-RS R9 replay at `5a6f0a00` used retrieved ERA5-Land
air with synthetic daily inputs. All three humidity sources preserved the
daily extrema over 17,544 hours. Cached replay made zero requests and
matched each standalone hourly file byte for byte. These data qualify
generation only. The outlet checks used the synthetic donors.

## R10 local Builder qualification

30 December 2026 · feat/r10-disturbed-oss from afc8d5867. The operator
requested R10 after the R9 checks. The [contract decision](artifacts/20261230_contract_decision.md)
landed at 3964fe399 before implementation. See the [local guide](artifacts/r10.md)
and [security review](artifacts/20261230_security_review.md). Both independent
reviewers cleared the local changes after fixes to saved pins, link
validation, review state, route isolation and the Climate fixture.

Use the R9 private mounts plus the three saved ERA5-Land blocks at /opt/air.
Run the following in the isolated runtime with disposable Redis, mounted
catalog, exchange library and native extension. Capture pytest basetemp
and /opt/receipt outside the checkout.

```sh
wctl run-pytest --profile python -- tests/microservices/test_disturbed_oss.py tests/nodb/test_forest_inputs.py -xqs
wctl run-npm lint
wctl run-npm test
```

Manual receipt 1bad4e2d8b364d149e1957158b0e5926 passed five tests
in 433.88 s with six warnings. The checkout and runtime passed validation.
Six new 731-day projects matched the R9 shared-climate controls, including
all model output hashes. The two gridMET copies had distinct identities
and identical effective results. Rejection of 61829 left the published
pointers unchanged. Both archive restores reproduced the expected file
hashes. Separately, a destination containing the source run ID triggered
a repeated replacement in the existing fork helper. See the guide for
the reproducer. Keep operational fork verification open.

Three additional jobs reused 17,544 cached temperature samples each and
made zero requests. The offline Parquet preparation used Arrow 23.0.1.
All decoded inputs and generated weather columns except run_id agreed
with the R9 Arrow 16.1.0 comparison. The two writers produced different
input file digests. All twelve R9 baseline rows and the five-OFE summary
also reproduced. Forest-RS records the separate audit and machine-readable
outputs in docs/work-packages/20261229_rock_outcrop/r10.

ESLint, 133 Jest suites (1,218 tests), 12 Node tests, changed-code broad
exception enforcement and focused Ruff checks passed. Regular Builder
remains the default. Keep the isolated app out of installed services.

The domain suite covered climates, soils, Disturbed, NoDb, project
configuration and input policy, WEPP runner, Builder routes, UI and
archive. Receipt 1b4bb45f43c143d4b961c886eeeb36c6 passed checkout and
runtime validation, with 2,189 passed, 53 skipped and 30,548 warnings
in 439.58 s. The manual fixtures run separately.

The first broad run stopped at the publication source guard. The exact
Disturbed OSS name lookup in managements.py required a new review. The
[full legacy matrix](artifacts/r10-matrix.md) reproduced all 768 output
digests and the report. Only the review record changed.

### R10 final regression · 30 December 2026

The Roads publication guard also tracked the mapping source. The
[516-profile review](artifacts/r10-matrix.md#roads-source-review)
confirmed unchanged outputs and kept the full-project warning. The
implementation is 8e98321b9, the legacy review is 6069f7395 and the Roads
review is 35a4d9c2c. The final isolated broad suite at 35a4d9c2c passed
14,936 tests with 578 skipped, 1,154 deselected and 31,415 warnings
in 2,311.84 seconds. Receipt 341b65ff431b4a0eb048064492fdff10 passed
checkout and runtime validation. Use `wctl run-pytest tests --maxfail=1`
with the R9 isolated runtime, separate from the manual fixture mounts.
Run the preflights serially in this checkout.

Forest-RS cc7d54e8 records the R10 audit and release handoff. Keep the
recipe private until the operator resolves the open release and regional
qualification questions. No production services or binaries changed.

### R10 installation · 30 December 2026

The operator requested the exact R10 stack in isolated WEPPpy development,
GitHub task branches and no changes to shared services. Forest-RS
[175bd632](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/175bd6321b5a377937d07f535fd38f80d7de96ae/docs/work-packages/20261229_rock_soil_builder/conus.md)
records the separate coverage requirement. Existing performance is
accepted and independent watershed validation moves to follow-on work.

The R7 source had the correct builder but its packaged binary predated
survey API 2. The locked offline build reproduced the R10 digest. Native
commit 105c6e0 packages it. A fresh GitHub clone supplied the CPython 3.12
package. All four task-branch image references agree. For the separate
[development image](artifacts/r10.md#isolated-development-installation--30-december)
the [inventory](artifacts/r10-runtime.json) preserves the exact recipe and
binary identities. A network-disabled check compared all 22 published native
files at both package roots, the inventory, the soil service executable,
and six model binaries and sidecars. All 52 hashes matched. Probing the
unmounted native package with the task source and read-only catalog returned
the original recipe revision and all six provider/reconstruction pairs.
Cache and notification services were unavailable in this offline probe.
The full replay uses an isolated Redis and the remote native clone at
the normal development mount, without a binary overlay.

The installed image passed all 15 manual, control and startup tests
with six warnings in 456.22 s. Receipt e25fbfe201054e60a498dd6870a30c0d
passed checkout and runtime validation. Follow the earlier R10 manual
command with tests/docker/unit/test_wepppyo3_interchange_startup_contract.py
added to the same run. The independent Forest-RS comparison matched the
six fresh projects, both gridMET forks, all three real-air replacements,
the 12 R9 shared and distributed rows and the five-OFE summary. No
production builds, live provider acquisitions or deployments ran.

### R10a and R10b · Offline coverage · 30 December 2026

Operator approval covers the separate continental build. The pinned Builder
and the deployed services retain their original release admission. Use
[the offline policy](../../schemas/forest-rs-soil-producer-contract.md#offline-continental-inventory-r10ar10b)
and [native source 1dfd349](https://github.com/wepp-in-the-woods/wepppyo3/commit/1dfd34937f70ca5393ba573c2532604b01d0bb6f).
Build forest_soils with Cargo release, locked dependencies and
extension-module. The isolated CPython 3.12 build used SHA-256
34b02781be9bc9ba48e2bb98860b3ff21d548f7ef8d465e47858754d9a91f583.
The base image stays at 105c6e0.

For the pinned October projection, coverage.catalog loads the signed-off
partitions once. Resolve the required partitions, merge their Units objects
and call coverage.build with the regular Disturbed footprints. Include
all source keys. Supply the entire OFE area even where part of it is
unmapped. Never use this path to swallow missing survey responses.
Inspect pN.base.evidence.json, pN.base.yaml, pN.soil.yaml and the
matching soils.parquet entries before evaluating proxy soils.

Forest accepted 331,762 units, including all 324,031 contiguous-state and DC
survey keys. The 324 partition summaries, staged hashes, decoded Parquet
records and 61 footprint cases matched on reversal. The combined checksum
is 7ec82c5232af015d4a916484abe3627f4882baf805ed93b5efb9b8c86101dd5d.
The original API 2 constructor reproduced all RS4 decisions. This prepares
inputs only. Keep scientific interpretation, project persistence,
restart checks and release promotion separate for RS5 and later stages.

The 20 coverage, native adapter and R9/R10 control tests passed. The R9
control files and R10 Builder audit matched the historical results. The
first run detected checkout changes during testing. The validated
repeat passed all 20 tests with six warnings in 412.67 s. Receipt
af5fa28b3f724a2e8b68c658cbc63419 passed checkout validation. The R9
and R10 control files matched again.

## R11 private Forest deployment · 30 December 2026

[Contract decision](artifacts/20261230_r11_contract_decision.md) at
e5315919c. [Runtime and gates](artifacts/r11.md). The candidate is
restored after two private withdrawals. Ordinary deployments remain
unchanged. Keep wider availability subject to review. Next is the
parent Forest campaign decision on R12 Cedar qualification.
