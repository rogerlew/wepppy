# Western Cascades burn-severity representation

[Results, watershed pairs and mixed hillslope counts](results.md) · [Independent correctness review](artifacts/correctness_review.md)

This read-only study compares the burn-severity distribution represented by single- and multiple-OFE WEPP hillslopes with the source soil burn severity (SBS) maps for seven paired watersheds. The unit of comparison is the watershed. Scope covers the default post-fire projects.

Completed 2026-12-17 UTC.

Security impact is low. The study reads existing artifacts and retains scientific summaries. It requires no new infrastructure, changes to projects or dedicated security review.

## Reproduction

Use the package directory as the working directory. The saved tables permit local analysis without connecting to production. Use the WEPPpy environment with pandas, NumPy and Matplotlib.

    python scripts/validate_model.py
    python scripts/analyze.py
    python scripts/mixed_hillslopes.py
    python scripts/figure.py

To repeat the read-only collection with access to the original projects, use the following commands. The model collector reads the retained post-fire run ZIP archives on wepp1, decompresses the individual input decks in memory and writes its output in this work package. Gage metadata comes from the USGS monitoring-locations API.

    ssh wepp1 python3 - < scripts/pairing.py > artifacts/pairing.csv
    python scripts/gages.py artifacts/pairing.csv > artifacts/gages.csv
    bash scripts/collect_model.sh

See the raster collection instructions below for the inputs to the common-footprint comparison.

## Quantities and denominators

Total variation distance is half the sum of the absolute differences between the modeled and reference percentages for the four burn classes. Its units here are percentage points (pp). For example, moving 5% of the watershed from low to moderate changes both percentages by five points and produces a distance of 5 pp. Smaller values indicate closer class-area distributions. Spatial agreement is the percentage of scored pixels whose assigned and mapped classes agree. Equal area shares can still put the classes in different locations.

In the whole-project comparison, the area represented by each OFE is its hillslope area times its fraction of total WEPP slope length. Each assignment is identified from the prepared soil input and checked against the archived land management classification. A separate calculation uses the width and length in the WEPP slope file directly. The target distribution is the project's normalized SBS on native TOPAZ hillslope cells. Unmapped background contributes to the lowest class here, consistent with modeling the full watershed. A model label of unburned means no burn treatment was applied. This includes ineligible land cover.

On the shared footprint, each pixel inherits its model class from the single hillslope or the MOFE segment containing it. Both projects are scored against the same pixels on the finer native grid (the single grid breaks resolution ties), using nearest-neighbor alignment for categorical maps. The source-classified comparison uses source map codes 1–4 and requires agreement between the two reference maps on each scored pixel. It excludes channel cells and background. The normalized comparison uses the project-processed reference. Raster segment areas can differ from the areas represented by the one-dimensional slope profiles. The two comparisons answer distinct questions about the model inputs and their mapped locations.

The seven watersheds are selected manuscript cases. North Fork Quartz is nested within Quartz, and several watersheds share the same fire. Summaries give each watershed one vote. Pixel counts measure mapped area and do not provide independent replicates.

### Recreate the reference evidence

The raster script needs NumPy and the GDAL Python bindings. With the production files mounted read-only, run the following command, setting OUTPUT to a study directory outside the project tree. Copy the resulting reference CSVs and metadata JSON into the package's artifacts directory.

    /usr/bin/python3 scripts/reference.py /geodata/wc1/runs OUTPUT

Use the finer grid spacing only to align class and model-unit labels. Repeating the 30 m pixels across 10 m cells preserves the underlying 30 m assignment. In the Lookout and Camp Creek inputs, the project color tables map code 15 to unburned. The restricted source comparison omits code 15 because the files also have an explicit class 1 and supply no independent label for 15. The full-project comparison includes the project's interpretation.

The optional independent archive check reads each saved archive alongside the live rasters. Run it from the workstation and retain standard output locally.

    ssh wepp1 python3 - $(cut -d, -f4 artifacts/pairing.csv | tail -n +2) < scripts/archive_check.py > artifacts/archive_check.csv

For source legends and source-file archive digests, run the following in an environment with the read-only run tree, GDAL and the package scripts. The collector records per-run histograms, available palette and category labels, and the parameters used for the normalized SBS.

    /usr/bin/python3 scripts/reference_audit.py /geodata/wc1/runs > artifacts/reference_audit.json

## Evidence guide

The [raster methods](reference_methods.md) describe both class encodings and the native and common grids. The [model directory](artifacts/model) retains one row per OFE with the hillslope ID, archived soil or management label, slope dimensions, area fraction and soil/slope hashes. Thirty-three single-OFE soil files lacked class labels. Their archived land management classes identified 28 developed hillslopes at Gate and five mixed-forest hillslopes at South Fork Bull Run as baseline. The model validation log columns are run ID, hillslopes, OFEs, hillslopes requiring the management label, and archive identity checks.

The four-class output method names are `whole_model` (model area and native normalized map including background), `slope_area` (same reference with width × length weights), `source_classified` (shared source codes 1–4), `common_classified` (shared normalized codes 0–3) and `common_background` (shared footprint with normalized gaps counted as baseline). In the burned-only outputs, each distribution is renormalized over its own low, moderate and high totals. This removes errors in the total area assigned a burn from the comparison of the three burned classes.

Run the independent numerical and count checks after regenerating the results.

    python scripts/review_scores.py artifacts
    python scripts/review_mixed.py
