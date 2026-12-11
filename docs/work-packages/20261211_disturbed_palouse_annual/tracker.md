# Disturbed annual rotation tracker

Local study completed 2026-12-11 UTC. The three new selections resolve in the US Disturbed map and its CSV mirror. The study covers all 36 planned cases. The requested mass, water and erosion outputs and the crop-specific limitations are in the [report](artifacts/report.md).

## Reproduce the study

From the repository root, use the WEPPpy environment and the archived single-OFE PCW regional donor projects. The study host retains the donors under `/workdir/pcw-annual-regional-20261209`. Choose a new staging directory for each run. Equivalent donors can be prepared using the [original regional replay](../20261206_palouse_fallow_tillage/artifacts/reproduce.md). Match the input digests in the receipts before comparing new results.

```bash
study=docs/work-packages/20261211_disturbed_palouse_annual/artifacts
PYTHONPATH=. python "$study/replay.py" \
  --donors /workdir/pcw-annual-regional-20261209 \
  --stage /workdir/disturbed-pcw-new-run \
  --output /workdir/disturbed-pcw-new-results
```

Compare the output annual.csv and receipts.json with the retained files. Native logs and model inputs/outputs for this study reside in `/workdir/disturbed-pcw-tuned-22/<station>-<map_unit>-<key>/`. The production management and rotation tests passed (15 tests). [Correctness review](artifacts/20261211_correctness_review.md)

## Source provenance

The source ZIP SHA-256 is `218ed0f4ae5d42f7e227eb04199fd7a802e87589f9e8641a5ed2cc4ecb131153`. The original source files match the following archive members after whitespace normalization.

| Key | Archive member | Catalog file under Palouse/ |
|---:|---|---|
| 223 | conv_till/ww_brly_pea_ct_1.man | ww_brly_pea_ct_1.man |
| 225 | mulch_till/ww_brly_pea_1.man | ww_brly_pea_1.man |
| 227 | no_till/ww_brly_pea_nt_1.man | ww_brly_pea_nt_1.man |

Each Disturbed entry now selects the corresponding file with a `disturbed_` prefix. The only source edits are the two cereal biomass energy ratios. [Calibration decision and fit trials](../../adrs/ADR-0177-disturbed-pcw-cereal-yields.md) · [Calibration plan](prompts/completed/cereal-calibration.md)

[Initial execution plan](prompts/completed/implementation.md)
