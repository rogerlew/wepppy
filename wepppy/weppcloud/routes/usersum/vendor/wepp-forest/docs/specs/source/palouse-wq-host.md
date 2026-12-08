# Optional Forest water-quality host

The Linux WQ build ports the annual harvest coupling and per-hillslope routing from Forest source `24a069700` onto the default branch. It compiles the default branch's soil capacity, hydrology, crop growth and calendar. WEPPpy release `wepp_261202_wqbeta3` was built from the earlier source line.

## Build and run

Provide a local checkout of WEPP-WQ containing commit `f2a99bf7906db066763f27a8f0bbb65ce84750c3`. The build helper stages that revision, applies the Forest coupling patch, and builds both executables with system GNU Fortran and zlib in an isolated directory.

```bash
tools/build_wepp_wq_pair.sh /path/to/WEPP-WQ /path/to/bin
export WEPP_HBP_VALIDATION_BINARY=/path/to/bin/wepp
export WEPP_WQ_VALIDATION_BINARY=/path/to/bin/wepp_hill
pytest tests/test_hbp_routed_areas.py tests/test_wepp_wq_annual_harvest.py
```

For a continuous agricultural hillslope, set `WEPP_WQ_CONFIG` to its absolute management manifest path in the hillslope process. The manifest names its databases, atmosphere, OFE management schedules and initial soil chemistry. Set `WEPP_WQ_BUDGET_FILE` to a new file to retain a daily constituent ledger. Other hillslopes and the watershed process run with both variables unset. The annual harvest routine records grain mass and crop phase at harvest, before clearing biomass or advancing to fallow. Chemistry uses these values at the end of that day.

The first crop lookup reads the manifest-relative `cropReferenceNumbers.dat` table once per hillslope process. Subsequent daily and OFE lookups use the in-memory table. Names keep file order so the first matching record selects the crop number.

The shared chemistry solver stores active and stable mineral phosphorus in double precision so small daily exchanges accumulate over repeated rotations. The ledger sums those stores at their native precision. Carbon-bearing residue with no phosphorus uses the zero limit of its carbon-to-phosphorus response. Carbon-free residue uses a neutral factor of one. Mineral transfer cannot withdraw more than the donor pool contains. The per-OFE and whole-period budget criteria retain their existing tolerances. [Upstream model decision](https://github.com/rogerlew/WEPP-WQ/blob/de93921040d4efa812249a35b6cad5f2d34da129/docs/decisions/mineral-phosphorus-inventory.md)

The solver also retains stable organic nitrogen at double precision. Its nitrogen stress feeds back into the physical crop growth limiter and can change reported harvest, cover, water or sediment on nutrient-limited crops. When positive ammonium process rates just above 5 °C both round to zero weights in single precision, the solver uses their resolved first-order responses to partition loss between nitrate and ammonia. The ordinary-rate path and budget acceptance thresholds carry forward.

## Watershed input

Select a separate `H<ID>.hbp` for each hillslope in a WQ mode-2 watershed deck. The reader maps IDs to physical areas and particle diameters. The mode-2 deck omits the ASCII master-file prompt. A standard Forest build continues to use the ASCII master deck and supports the mixed-component hydrograph records. HBP carries aggregate flows. Use the standard build for analyses requiring component-specific routing. Chemistry outputs and budgets describe hillslopes. The watershed simulation routes water and sediment.

The common-year padding in HBP schema 2 occupies day 366 on disk. The reader skips that slot at the next January 1, verifies the year and Julian day before routing each continuous record, and retains actual leap days. The writer labels new shards `wepp-gregorian-v1` and uses the shared Gregorian year length, including at century boundaries. The runtime rejects legacy calendar shards. Rebuild all hillslopes before routing. The paired wepppyo3 converter validates each stored payload and omits synthetic common-year day 366 in physical-day exports of new shards.

## Timing regression and qualification

The committed two- and three-hillslope Disturbed fixtures route peak upstream channel runon on Julian days 2, 95 and 295 in successive years. Given the same three hillslope files, the released beta 3 watershed executable produced days 2, 96 and 297. The peak magnitudes matched. Release beta 3 multi-year watershed results spanning a common-year boundary require a timing review. Hillslope chemistry runs use the physical hillslope calendar independently of this reader.

Supplementary Palouse validation uses all eight six-year treatments and a common wheat–lentil control. Each scenario contains two hillslopes with chemistry and one pasture with hydrology only. Acceptance checks cover dated N/P harvests, daily and full-period mass balance, 45/90 lb N/ac treatment pairs, and all three contributing areas in the watershed report. The outlet area is 31.66 ha.

## Chemistry input diagnostics

The optional Linux WQ host requires a finite number on each of the eleven soil parameter records. Documented negative sentinel values still select the model defaults. Each fertilizer or pesticide database entry must supply its required fields on one physical record. A malformed field stops initialization and reports the input path, one-based record, field and original text. Correct the named input and rerun the hillslope. [Native regression cases](../../../tests/test_wepp_wq_numeric_readers.py)

## Residue incorporation and nutrient return

In the Forest chemistry host, harvest exports nutrients in grain and returns the remaining plant N and P to fresh organic pools. Tillage can subsequently transfer dry residue from the standing and flat stocks into the soil profile. This internal transfer supplies zero external N and P to the budget. The daily buried residue field reports the layer's current dry-mass stock in kg/ha. The surface-residue field represents standing cover mass and excludes flat straw. Use WEPP's daily plant output to account for all physical residue stocks.

For runs built with beta 5 revision 4 and earlier Forest hosts with this coupling, an implement that buries residue could credit the same soil with extra N and P using the nutrient fractions of the growing crop. This also affects direct drilling when the opener incorporates straw. Compare affected nutrient, yield and erosion outputs by rerunning with the qualified correction. A closed historical N/P ledger included the additional input under burial. External residue amendments, forage removal and grazing nutrient recycling require explicit, independently validated management inputs.
