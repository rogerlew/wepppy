# Build the Palouse Agriculture interface

## Purpose and starting point

Starting at `add6ddd54`, deliver a developer-role Internal Beta for comparing rotations, tillage and fertilizer in the Palouse. A tester edits existing Landuse selections, runs WEPP, then runs two Agriculture scenarios over the same original cropland. The selected management controls chemistry. Use the detailed [MVP specification](../../../../schemas/palouse-agriculture-mvp.md) and keep the [package tracker](../../tracker.md) current.

## Progress

- [x] 2026-12-11 — Sort Omni Agriculture treatment descriptions and verify the initial and saved treatment keys in the rendered select.

- [x] Qualify a replacement matched Linux pair against physical daily routing keys and the canonical Rust export. Follow ADR-0100. Preserve historical inputs and rerun the parent and each scenario from hillslopes through reports.

- [x] 2026-12-02 22:00 UTC — Locate existing boundary, management sources, beta 2 pair and canonical soil behavior. Register implementation package.
- [x] Commit the reviewed interface contract at `6bd1c2620`.
- [x] Record the approved class-82 wheat–barley–fallow rotation.
- [x] Diagnose the zero-yield Hangman calendar and verify a corrected physical candidate over three cycles. [Native diagnosis](../../artifacts/20261202_wheat_lentil.md)
- [x] Validate the wheat–lentil fertilizer comparison and launch treatment in the application.
- [ ] Wire and validate the preset, entitlement, boundary and exact map.
- [x] Persist landcover provenance and verify both landuse edit paths.
- [x] Prepare and execute a mixed parent with management-owned WEPP-WQ.
- [x] Execute and compare all eight Agriculture children on the mixed watershed.
- [ ] Complete launch-access and browser acceptance.
- [x] Add the reviewed Palouse guide to Help and the Interfaces card. Verify the rendered document, navigation and search. [Review dispositions](../../tracker.md#end-user-guide-review)

## Plan of work

### 1. Settle the catalog and contracts

Inventory the checked-in Palouse rotations and Dobre/Brooks’s crop lookup, field histories and management files from `mdobre-undimmed-cellulite/ag_fields/` on wepp1. Use the retained run as a read-only source. Compare actual operation sequences, identify shared parameterizations, and record the agronomic source and rainfall setting for each supported choice. Use the owner-approved winter wheat → spring barley → summer fallow rotation for class 82. Start the dose comparison with winter wheat–lentil at 45 and 90 lb N/ac on wheat and zero on lentil. Record the product, placement and receiving crop so an autumn wheat application after lentil harvest is attributed correctly. A publishable entry must have a complete rotation and a dated program.

Before runtime edits, checkpoint the scope against the landuse edit, upload, WEPP-WQ and Omni contracts. Write the compatibility plan for older Landuse records, manual WQ projects and invalidated source rasters. Record approval, obtain two independent read-only contract reviews and commit the amended canonical contracts and dispositions as an ancestor of implementation. Record the commit in the tracker. [Contract-first standard](../../../../standards/contract-first-change-standard.md) · [Parameterization standard](../../../../standards/parameterization-adr-standard.md)

### 2. Register the preset and exact management catalog

Base the preset in `wepppy/nodb/configs/` on plain Palouse. Set WBT, single OFE, the checked-in map boundary with `intersects`, required `weppwq`, management input source, and the existing Omni dependencies. Exclude Disturbed. Use `wepppy/weppcloud/feature_registry/` for Internal Beta presentation and enforce the developer entitlement on direct creation. Check both the packaged preset and its project-owned snapshot.

In `wepppy/wepp/management/`, resolve the exact `palouse-agriculture` map before the legacy substring match. Carry that identity through the upload allowlist and worker. Give each crop option a stable numeric key, physical management, `DisturbedClass` of `agriculture crops`, and inline `FertilizerProgram`. Keep pasture/hay and other noncrop mappings usable. Read the file selected for 82 and fail by key for a missing catalog or incomplete crop program. Exercise an intersecting Hangman Creek extent, edge contact and a disjoint extent near Boise.

### 3. Build and edit landuse with source provenance

Extend `wepppy/nodb/core/landuse.py` at the common NLCD/upload build to retain the original dominant class per hillslope with source, catalog and delineation identity. Keep editable management keys in `domlc_d`. Make successful rebuilds replace the footprint together with its provenance. Ordinary edits and reloads preserve it. Recover older records only from matching inputs, otherwise request a rebuild. Distinguish a valid empty crop footprint from a missing one.

Use existing Apply Mapping Edits and Modify Landuse selectors. Verify a bulk change by current management, an individual override, and a corrected upload that exchanges classes 81 and 82. Check a published crop key on upload, unknown source code rejection, stale geometry, summary areas and saved keys after reload. [Landuse modification](../../../../schemas/landuse-modification-contract.md)

### 4. Run a mixed parent through canonical soils and WEPP-WQ

Extend the WEPP-WQ controller, WEPP preparation and run controls for `[weppwq] input_source = "management"`. Resolve each **current** management key, translate the hillslope ID to a WEPP ID, expand rotation phases and convert nutrient rates to product mass. Stage each agricultural manifest and every referenced input, including crop reference numbers, soil pools, burial fractions and dated chemistry operations. Validate the exact supported beta 2 input format and release capability. Keep the manual beta editor for manual projects. In management mode omit its editor, navigation and toggle and enforce ownership on direct mutation requests.

Run the same selected binary on all hillslopes. Cropland gets a manifest through zero-application phases and noncropland runs without one. Reconcile generated inputs and daily outputs on reassignment and retry. Build soils normally, including a crop and pasture sharing one SSURGO map unit. Verify default and explicit soil headers in the source and prepared files. [WEPP-WQ inputs](../../../../schemas/wepp-wq-contract.md) · [Soil decision](../../../../adrs/ADR-0160-agricultural-hillslope-ksflag.md)

### 5. Compare Omni Agriculture scenarios

Extend `wepppy/nodb/mods/omni/omni.py` and `omni_mode_build_services.py` with Agriculture dispatch for a parent and children without Disturbed. Filter the treatment selector and server-side admission identically by catalog tag and defined program. Persist the key in scenario identity. Apply it to the original crop footprint, inherit the parent’s other current assignments, then rebuild child inputs. Honor an explicit rerun in direct and queued execution even when erosion output matches.

Compare two children by the same hillslope ID and date in the existing Omni summary and run browser. Reconstruct scheduled N, verify the offline native fertilizer-N budget, and read fresh daily chemistry and ordinary erosion outputs. Include an original cropland hillslope edited to grass and an original pasture hillslope edited to crop. Check their different scenario targeting and manifest eligibility. Remove a daily output, request a rerun and verify regeneration and parent/sibling isolation. [Omni baseline](../../../../schemas/omni-baseline-contract.md)

## Validation and recovery

Run focused tests via `wctl run-pytest` as each milestone lands. From the implementation checkout, use `wctl run-npm lint` and `wctl run-npm test` for controller changes, `wctl check-rq-graph` if queue wiring changes, and `wctl run-pytest tests --maxfail=1` for handoff. Document the fixture, exact command, binary revision, consumed inputs and outputs. Complete the [MVP acceptance cases](../../../../schemas/palouse-agriculture-mvp.md#mvp-acceptance) in a disposable mixed watershed through ordinary controls and direct requests. Retain the run-relative paths and decoded values. Missing manifests, incomplete chemistry, unauthorized direct actions and stale provenance must yield the specified errors. On failure preserve the last valid source, rebuild dependent state and rerun in the affected project or child. Record any environment or release checks still pending.

## Surprises & Discoveries

The revision 6 catalog offers three tillage systems for each fallow frequency. The regional study comprises 216 runs of 18 treatments across 12 climate and soil combinations. The guide uses this integrated catalog and study.

Beta 3 routed the wrong upstream day after common-year padding. Its historical PASS export also exposed synthetic day 366 as month 13. The daily audit distinguishes these two errors. [Timing comparison](../../artifacts/20261202_timing_review.md)

The prepared wheat–lentil pair delivered the expected N masses on all three autumn planting dates. Grain nutrients were absent from both ledgers at harvest. Validate an upstream harvest fix before accepting nutrient-loss outputs. [Coupling evidence](../../../../adrs/ADR-0162-palouse-wheat-lentil-calendar.md#fertilizer-comparison-and-beta-2-limitation)

The legacy map assigns corn/soybean to class 82. The existing map also tags pasture as agriculture, so a tag alone cannot identify a publishable treatment. Omni currently initializes Disturbed before dispatch by scenario type. Each behavior has a regression case above.

## Decision Log

Use a wheat–lentil nitrogen comparison throughout the guide to keep the land, weather, crop sequence and field operations matched while the reader interprets costs and losses. Use the existing Workflows and Modules Help section for discovery.

2026-12-03 UTC — Pair the Forest Gregorian calendar with the shared wepppyo3 release under ADR-0100. Rebuild from hillslopes to regenerate the physical routing inputs. The owner requested a [separate package for chemistry interchange](../../../20261202_wepp_wq_output_interchange/package.md).

2026-12-02 — The owner approved the literature-guided wheat–lentil calendar for use in the next paired N trial. Day 237 places pulse harvest before the September harrow. The native run completed three crop cycles. [Accepted dates and rationale](../../../../adrs/ADR-0162-palouse-wheat-lentil-calendar.md)

2026-12-02 — The owner approved winter wheat → spring barley → summer fallow for class 82 after reviewing the native harvests. [ADR-0161](../../../../adrs/ADR-0161-palouse-class-82-rotation.md)

2026-12-02 — The existing tools assign a complete treatment key. Source class controls scenario membership, current management controls chemistry, and the project soil setting controls the generated soil header. This allows an individual edit or a corrected raster without duplicating shared soils.

## Outcomes & Retrospective

The contract and independent implementation slices are recorded in the tracker. Source inventory and native crop-calendar trials are complete. The class-82 tillage and fertilizer treatment, runtime wiring, generated inputs, native comparisons and independent release reviews remain open.

The original Hangman wheat phase plants immediately before harvest on day 288. A phased candidate using regional harvest day 227 produced three positive wheat harvests after autumn sowing. The wheat–lentil N comparison remains open.

The owner authorized a local native correction. Forest candidate `eb6f3db88` restored crop N and P exports on each verified harvest. The initial application trials used beta 2. [Candidate comparison](../../artifacts/20261202_candidate_harvest_budget.csv)

All eight Agriculture RQ jobs completed on the mixed watershed. The lower and higher wheat–lentil programs had distinct input and export totals. The soil depth, PMET name and child config repairs are documented in the [mixed-watershed replay](../../artifacts/20261202_mixed_watershed.md).

The final coordinator summary uncovered a shared Forest HBP area-index defect. Beta 2 and the harvest candidate report 12.1, 16.6 and 0.0 ha for hillslopes of 2.9, 12.1 and 16.6 ha. The owner approved correcting and qualifying the shared reader. The corrected pair passed both Disturbed geometries, all eight Agriculture scenarios and the coordinator rerun.

The Palouse preset now selects the locally qualified, vendored `wepp_261202_wqbeta3` pair (Forest model `24a069700`, release package `58f267edf`). Final pooled execution completed all eight jobs plus compilation and finalization. Native pytest passed 225 tests with two skipped, the hillslope watchlist passed 19/19, and post-vendor focused WEPPpy tests passed 51/51. The broad PRISM and aggregate Fortran fixture failures and remaining browser acceptance are recorded in the [qualification evidence](../../artifacts/20261202_mixed_watershed.md).

Beta 4 supersedes the beta 3 timing results. The matched release passed daily comparisons for the mixed parent and all eight Agriculture scenarios, including final RQ reports. Raw WQ output interchange is queued in its own package. [Final timing review and release identities](../../artifacts/20261202_timing_review.md)

The candidate guide passed independent scientific and accessibility review after revisions. The tracker records the [verified publication paths, browser checks and review dispositions](../../tracker.md#end-user-guide-review).
