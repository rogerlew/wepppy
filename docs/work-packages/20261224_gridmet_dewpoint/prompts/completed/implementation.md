# Preserve gridMET humidity and wire the Jimf clipping preference

Completed 2026-12-24 UTC in [PR #889](https://github.com/rogerlew/wepppy/pull/889).
Both writers preserve humidity and Jimf users can opt out of clipping.
See [verification](../../artifacts/verification.md) and
[review](../../artifacts/20261224_correctness_review.md).

## Purpose

Users should see the unadjusted derived dew point (TD) in acquired
gridMET Parquet and mapped cligen-rs v2. Jimf CLIGEN users should be
able to preserve the historical daily minimum temperature (Tmin) floor
or turn it off for the next build. The deliverable is a working control
with verified files. This scaffold alone cannot close implementation.

## Progress

- [x] 2026-12-24 UTC. Traced both writers, the PRN converter and text consumers. Prepared ADR-0192 and the contract amendment.
- [x] 2026-12-24 UTC. Both reviewers approved PR #887. Recorded the checkpoint and accepted all recommendations.
- [x] 2026-12-24 UTC. Implemented and exercised both writers, clipping, persistence and UI.
- [x] 2026-12-24 UTC. Verified generated files and reran focused gates with batch contention coverage.
- [x] 2026-12-24 UTC. Passed the broad suite and retained the receipt.

## Surprises & Discoveries

The PRN serializer `df_to_prn` in `wepppy/climates/cligen/cligen.py`
changes temperatures to rounded Fahrenheit in place. PRN has no humidity
column. Comparing acquired data only with generated v2 misses an upstream
floor because both can contain the same incorrect value.

Jimf interpolated workers previously wrote directly into the active directory.
The metadata comparison alone could not protect the files. SNOTEL supplies
row numbers for its gridMET radiation and dew point overlays, so the current
date matcher ignores them. Preserve that behavior under ADR-0192.

## Decision Log

On 2026-12-24 UTC the operator requested a checked Jimf option with a
seasonal ET hint. Use the original gridMET °C minimum for compatibility.
The operator assigned broader testing to implementation. Earlier experiments
predating the checkbox cannot satisfy the verification gates.

Use the existing Daymet pattern to retain failed attempts and publish
copies only after the locked snapshot comparison. Keep the separate
centroid and revision commit boundaries. The two reviewers confirmed the
checkpoint ancestry and the producer reviewer cleared the added retention
and readback coverage at 15:25 UTC.

## Context and Orientation

Work in rogerlew/wepppy from current `origin/master` including the approved
checkpoint. Use a separate task branch and PR. Read `AGENTS.md` and local
instructions for each touched area. Follow ADR-0192, the gridMET section of
`docs/schemas/cligen-executable-selection-contract.md` and this package's
`artifacts/20261224_contract_decision.md`. Jimf means the Fortran cligen532
binary. The mapped route supplies a table directly to cligen-rs. PRN is
a text input containing precipitation and daily temperatures.

## Plan of Work

First finish the contract checkpoint. Add failing tests before changing
behavior. Use `tests/nodb/test_cligen_observed_producers.py` to compute TD
from original temperature and RH extrema before either client runs.
Verify both point and spatial writers under `wepppy/climates/gridmet/`
in `gridmet_singlelocation_client.py` and `client.py`. Remove the acquisition
floor. Preserve timestamps, missing suffixes, RH and the existing formula.

In `wepppy/weppcloud/templates/controls/climate_pure.htm`, use the Advanced
options checkbox pattern. Wire `controllers_js/climate.js` and
`routes/nodb_api/climate_bp.py` under the same root. Store the Boolean
in `wepppy/nodb/core/climate.py` and update stubs. Use existing locked
persistence. Check the actual rendered label, associated hint, keyboard
operation, hidden states, failed saves and reload with explicit false.

In `wepppy/nodb/core/`, propagate the effective preference through
`climate_multiple_build.py`, `climate_observed_build.py` and
`climate_gridmet_multiple_build_service.py`. Keep acquisition values
separate from PRN conversion. In `climate_build_helpers.py`, apply the
floor only at eligible text replacements. Preserve Rust PRN and the
SNOTEL and DEP NEXRAD supplemental text behavior. Verify the mapped
branch bypasses the adjustment. Check the accepted text after revisions
and precipitation scaling, then update `docs/ui-docs/cligen-generator.md`.

## Concrete Steps

Use a leap year with dry, equal and above-Tmin cases. One useful input
has Tmin 3.729 °C, Tmax 12.89 °C, RHmin 30.13% and RHmax 86.9%. With
MetPy 1.6.2 this yields TD near 0.6523 °C. Expect Jimf text 3.7 °C when
checked and 0.7 °C when unchecked. Use RH 85% and 99% on February 29 to
check a value above Tmin. Include an unpublished suffix and an internal
gap. Never infer a past adjustment from equality alone.

## Validation and Acceptance

Run from the implementation checkout. Start with rendered UI, controller,
persistence and full climate domain checks. Rebuild the controller bundle
as documented in the controller instructions. Include the new cases in
the targeted suites.

    wctl run-npm lint
    wctl run-npm test
    wctl check-test-stubs
    wctl run-stubtest wepppy.nodb.core.climate
    wctl run-pytest --profile python -- tests/weppcloud/routes/test_pure_controls_render.py tests/weppcloud/routes/test_climate_bp.py tests/weppcloud/routes/test_climate_report_template.py tests/nodb/test_cligen*.py tests/nodb/test_climate*.py tests/climate/test_cligen_*.py tests/climates/gridmet tests/climates/test_gridmet_propagation.py -q -rs

Use real writers, the actual Fortran and Rust executables and a disposable
project. Compare input-derived TD against point and spatial acquisition
Parquet, staged mapped forcing and `weather.cli.parquet` v2. Assert exact
RH preservation. Compare Jimf text with the default, enabled and disabled
settings. Verify unchanged PRN bytes and non-TD fields with identical seed
and weather. Check the active report, prepared `wepp/runs` hillslope and
channel files, a WEPP run and archive restoration. Check a stale build,
failed save and unauthorized write alongside successful cases.

**Required broader test after focused checks.** Use the isolated worktree
instructions in `tools/wctl2/docs/worktree-tests.md` and run the repository
suite against the final implementation revision.

    wctl run-pytest --preflight-only -- tests
    wctl run-pytest -- tests --maxfail=1

Supply matching runtime assets if needed. Record the command, revision,
receipt, exit status, counts and skips. Resolve regressions and repeat
on the final candidate. A preflight, changed-source run, interruption or
earlier prototype result cannot substitute for the broader test. Follow
repository gates for changed files, document any verified baseline issues,
and complete correctness review before marking the package complete.

## Idempotence and Recovery

Keep fixtures in disposable directories. Retry from original metric inputs.
Never repair old acquisitions in place. Revert the preference and its
producers and consumers together if legacy behavior or raw data regress.

## Outcomes & Retrospective

The first six producer regressions reproduced the floor. Real project
tests now cover Jimf rebuilds, revision and stale workers. Chromium exercised
the actual rendered checkbox.
The first broad run exposed an outdated argument assertion outside the climate
globs. Added batch climate/RAP contention coverage and verified failed
single builds. The final focused run passed 1,140 with 15 skipped. The
repository run passed 15,117 with 328 skipped and 1,154 deselected on
`0b1fece83ebca963e7de8dca71ec11ff2c3c88aa`. The verified producer is
`245d6684b6863b32bc85a11fc2d094becd982096`. The only missing focused
fixture after the Redis rerun was the historical breakpoint project.
Separate calibration and deployment remain out of scope.
