# Palouse Agriculture implementation tracker

**2026-12-02 22:00 UTC** — Package opened against `add6ddd54`. The specification review and soil-default work are prior inputs. Interface implementation is in progress. Beta acceptance is pending. [Brief](package.md) · [Active ExecPlan](prompts/active/implementation.md)

| Milestone | State | Evidence to retain |
| --- | --- | --- |
| 1. Catalog decisions and contract checkpoint | Checkpoint approved; eight treatments implemented | Approved class-82 key, publishable treatment list, source and proxy record, migration plan and reviewed contract commit |
| 2. Preset, access and catalog loading | Preset and entitlement implemented; live launch pending | Authorized launch, refused direct creation, WBT extent checks, exact map resolution and complete treatment entries |
| 3. Landuse builds and edits | NLCD, corrected raster and bulk and individual edits verified | NLCD and corrected-upload classes before edits, current keys after edits and reload, source identity after rebuild |
| 4. Management-owned WQ and shared soils | Mixed soils, dated inputs and six-year harvest ledgers verified with beta 3 | Mixed parent run, dated N schedules, shared-map-unit soil headers, native outputs and manual-beta regression |
| 5. Omni Agriculture and beta acceptance | All eight Agriculture children and coordinator retry passed. Browser acceptance remains open | Parent and two child comparisons, direct and queued reruns, independent review dispositions and tester instructions |

## Decisions still needed

- The owner approved winter wheat → spring barley → summer fallow for class 82. The implementation uses mulch till and Reference N as working defaults.
- For each proposed release option, resolve product analysis, placement, initial conditions, crop reference names and shared crop proxies. Resolve barley and fallow rates for their rainfall zones before publishing those choices. The wheat–lentil pair is the first comparison case.
- Record the evidence for adopted parameterizations under the repository ADR standard. Record deferred catalog entries and the missing source for each. [Catalog and class-82 rotation](../../schemas/palouse-agriculture-mvp.md#management-catalog) · [Fertilizer programs](../../schemas/palouse-agriculture-mvp.md#fertilizer-programs)

## Evidence and handoff

Attach the reviewed contract revision, changed paths, test commands and receipts, run-relative inputs and outputs, and review dispositions as work proceeds. Record local validation, environment validation and deployment separately. The prior soil package has targeted regression evidence and records its broad-suite limitation. [Soil validation](../20261202_soil_ksflag_default/tracker.md)

## Implementation checkpoint

Contract checkpoint `6bd1c2620` received two independent reviews. The exact catalog resolver, original landcover footprint and management-mode editor/disable guards are implemented. Focused runs passed 10 management-map tests, 9 landcover-upload tests and 3 selected WQ tests. At this checkpoint the launch catalog, preset and chemistry generation were still pending. Subsequent work is recorded below. See the [catalog preflight](artifacts/20261202_catalog_preflight.md) for the zero-yield winter wheat and the successful regional physical rotation checks. The owner approved the three-year rotation after reviewing these trials.

The broad worktree run stopped at the existing PRISM historic dewpoint regression after 341 passes and 27 skips. The same test failed during the preceding soil package. The worktree receipt is `.wctl-test-runs/e10ac0d4aca54a9f9a54855bc8f7de6e/receipt.json`. No Palouse launch or native chemistry acceptance is claimed.

The six-year physical trial isolated the Hangman day-288 planting/harvest collision and verified the corrected winter crop across three cycles. The candidate uses a regional harvest-date proxy. Its fertilizer treatment and mixed-watershed acceptance remain open. [Native diagnosis and candidate](artifacts/20261202_wheat_lentil.md)

The owner-approved regional calendar retains both Hangman drilling dates and sets lentil and wheat harvests to August 25 and August 15 respectively. The six-year physical trial reproduced the intended crop order in each cycle. [Accepted calendar](../../adrs/ADR-0162-palouse-wheat-lentil-calendar.md)

The six-year wheat–lentil fertilizer comparison passed dated N-input and ledger closure checks at 45 and 90 lb N/ac. Beta 2 emitted zero harvest N and P despite positive grain yields. Mixed-watershed and Omni acceptance remain open. [Native coupling finding and evidence](../../adrs/ADR-0162-palouse-wheat-lentil-calendar.md#fertilizer-comparison-and-beta-2-limitation)

Local Forest candidate `eb6f3db88` corrected annual grain export on every expected harvest date across all eight treatments. Each six-year N/P budget passed. The unchanged beta 2 run with chemistry disabled and the candidate produced identical physical outputs with chemistry disabled. Native tests passed (20), focused application tests passed (337, two skipped), and frontend lint and tests passed (1,124 Jest and nine Node tests). Candidate executable SHA-256 is `9bb5d938a569311c0a4599f0b5148d77939a1cef21004a54bfaa8d73a9812117`. Candidate release qualification and mixed-watershed/Omni acceptance remain open. [Candidate budget evidence](artifacts/20261202_candidate_harvest_budget.csv)

## Mixed-watershed qualification

Forest beta 3 completed the mixed parent and all eight queued Agriculture children. The per-treatment ledgers passed and the unchanged hillslope reproduced the parent daily file in each child. [Mixed-watershed replay and repairs](artifacts/20261202_mixed_watershed.md)

The final coordinator summary uncovered a shared Forest HBP area-index defect. Beta 2 and the harvest candidate report 12.1, 16.6 and 0.0 ha for hillslopes of 2.9, 12.1 and 16.6 ha. After the owner authorized the shared fix, Forest `24a069700` restored all three areas. Both Disturbed regressions passed. The parent, eight children and coordinator retry completed with corrected routing.

The Palouse preset now selects the locally qualified, vendored `wepp_261202_wqbeta3` pair (Forest model `24a069700`, release package `58f267edf`). Final pooled execution completed all eight jobs plus compilation and finalization. Native pytest passed 225 tests with two skipped, the hillslope watchlist passed 19/19, and post-vendor focused WEPPpy tests passed 51/51. The broad PRISM and aggregate Fortran fixture failures and remaining browser acceptance are recorded in the [qualification evidence](artifacts/20261202_mixed_watershed.md).

The beta 3 timing review reproduced delayed daily upstream runon and month 13 in the daily PASS export. The replacement candidate passed physical-date checks for the mixed parent and all eight Agriculture children. Raw chemistry interchange is queued separately. [Timing review](artifacts/20261202_timing_review.md) · [WEPP-WQ output interchange](../20261202_wepp_wq_output_interchange/package.md)

Beta 4 was built from Forest `eb48e97e1`, packaged in `3ad0fd36b` and paired with wepppyo3 `4b2828d46`. The native suite passed 1,836 tests and the watchlist passed 31/31. The mixed parent and eight final RQ children reproduced the native daily chemistry and outlet events. All nine PASS exports contained 6,576 physical rows. [Final timing audit](artifacts/20261202_timing_review.md#reproducing-the-release-check)
