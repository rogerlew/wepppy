# Reproduce the Palouse validation

The regional study uses the normal run-Wepp queue for every case, including the independent mulch-till repeat. The submission tool seeds a new Palouse preset with an existing map, delineation and initial land cover. It calls the same Landuse assignment, Climate build and Soils build used by the runs page. RQ owns the subsequent preparation, model execution, watershed run and interchange. Validation starts at the production service and queue boundary.

## Inputs and execution

Use the retained archive described in the qualification record. It contains the upstream donor, regional SSURGO SQLite database, compiled releases and completed projects. The donor supplies the same single-OFE agricultural hillslope to every case. The four soil choices use the retained [regional frequency counts](qualification/soil-selection.json).

1. Give the candidate application and its RQ workers the same private Redis instance and a fresh sharded run volume mounted at `/wc1/runs`. Workers listen on the default queue. The validation instance used a private loopback network and local query-catalog coordination. Install the paired Python wrapper and native module together.
2. Write a unique identifier to `/wc1/runs/.private-palouse-validation` and set the RQ Redis database key `palouse-validation:instance` to the same bytes. The submission tool checks both before creating a case. Place the retained upstream project and database at `/study/donor` and `/study/regional.sqlite`.
3. Submit the matrix and its independent repeat from the checkout. Each invocation needs a fresh prefix. The revision identifies the preset source. Jobs return a parent ID immediately. Follow child jobs through the final completion job.

```bash
python -m tools.palouse_tillage_validation --matrix --runid pv-matrix \
  --donor /study/donor --soil-cache /study/regional.sqlite --revision "$(git rev-parse HEAD)"
python -m tools.palouse_tillage_validation --runid pv-witness --station 456789 \
  --map-unit 68563 --treatment 82 --donor /study/donor \
  --soil-cache /study/regional.sqlite --revision "$(git rev-parse HEAD)"
```

4. Collect the finished projects into a new directory. The collector checks input identity, native completion, chemistry and physical calendars, surface treatments, fertilizer events and annual physical outputs. It compares the independent Pullman mulch-till repeat before publication.

```bash
python -m tools.palouse_tillage_report --output /study/report \
  --witness /wc1/runs/pv/pv-witness --projects /wc1/runs/pv/pv-matrix-*
```

5. Regenerate just the signed comparisons and Markdown from the retained CSV files with `python -m tools.palouse_tillage_report --output /study/report`. The command rechecks the reported case means against the scored annual records.

## Reading the evidence

Each case retains native run controls, management, chemistry, the CLIGEN realization and source and prepared soils. The manifest uses paths relative to each project. The report uses the Agriculture annual hillslope reader. It divides kg/ha by 1,000 for t/ha. Daily WAT includes runoff on subevent days. The annual watershed LOSS hillslope volume reconciles with WAT on PASS event dates. The collector independently sums delivered sediment from event volume and the five sediment concentrations. LOSS prints both measures to tenths. The reconciliation allows half the last printed digit plus two parts per million for intermediate native precision.

The field schedules, fertilizer program and conductivity travel together. A signed annual difference describes the complete modeled tillage treatment under one station realization and soil.
