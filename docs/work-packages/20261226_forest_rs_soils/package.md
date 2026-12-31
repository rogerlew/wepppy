# Editable soils for Forest-RS

26 December 2026 · Opt-in candidate in [PR 897](https://github.com/rogerlew/wepppy/pull/897) · [Tracker](tracker.md) · [Contract](../../schemas/forest-rs-soil-producer-contract.md) · [Evidence](artifacts/evidence.md)

## December 28 conductivity amendment

[ADR-0194](../../adrs/ADR-0194-forest-survey-bottom-conductivity.md)
changes the base conductivity for newly generated Forest-RS survey soils.
A mapped contact uses the survey value converted to mm/h. An unmapped
contact uses 0.10 mm/h. Existing bases retain their saved conductivity
until regenerated. Explicit overrides still take precedence. See the
[updated contract](../../schemas/forest-rs-soil-producer-contract.md#forest-rs-survey-bottom-conductivity)
and [cached profile checks](tracker.md#december-28-survey-bottom-check).
The original source parity and full-history results below apply to their
recorded revisions.

## What to review

Keep each OFE's base properties intact. Change its `specialization` object to change treatment. Remove the object to recover untreated conditions. Forest-RS applies the changes once, whether reading the document directly or exporting V7778 for the installed WEPPpy runner. A hillslope can use the same base under multiple treatments.

For example, Cedar hill 1 has a 330 mm horizon with vertical conductivity 32.4 mm/h. This entry sets 100 mm/h through 200 mm. The remaining 130 mm keeps 32.4 mm/h. A subsequent `{multiply: 2}` override would yield 64.8 mm/h.

```yaml
specialization:
  lookup: forest
  land_use: forest
  texture: loam
  surface_ksat_mm_h: 100
  interrill_erodibility_kg_s_m4: 400000
  rill_erodibility_s_m: 0.00002
  critical_shear_pa: 3.5
```

## Integration

- The [opt-in preset](../../../wepppy/nodb/configs/disturbed-rs.cfg) uses gridded SSURGO, Disturbed V7778, the existing 261222 binary, hourly water, frost and KSFlag. The separate [management mapping](../../../wepppy/wepp/management/data/disturbed-rs.json) begins with the existing disturbed values. No new calibration.
- WEPPpy keeps database selection, fallback, Rosetta estimates, provenance, treatment matching and saved settings. The native wepppyo3.forest_soils API derives survey profiles and reads base V7778. The [adapter](../../../wepppy/soils/forest_rs/) retains the existing SSURGO summary writer and 200 mm boundary for generated survey products. No native object enters NoDb. No soil mutation runs in a process pool. Slope and management workers remain available.
- The authoritative preparation source is soils/&lt;key&gt;.soil.yaml for specialized profiles or soils/hill_&lt;topaz_id&gt;.mofe.soil.yaml for stacks. An original, untreated .sol may seed a profile. Project preparation writes wepp/runs/p&lt;wepp_id&gt;.soil.yaml with the saved depth, saturation, bed conductivity and anisotropy controls. The exported .sol remains the file used by the released runner, SoilSummary and soils.parquet. Its comment binds both byte streams for stale-pair detection.
- Forest-RS 962f6446 documents the schema at docs/run-files/v1/soil.md and includes docs/run-files/v1/cedar.soil.yaml. The active fields distinguish V7778 prepared fractions from survey whole-soil water. The operator's [ownership amendment](artifacts/20261226_contract_decision.md) supersedes inspection-only YAML.

## Limits and next decision

The [native extension](artifacts/native-receipt.json) is installed for WEPPpy development. The opt-in preset still requires the Forest-RS companion and fails preflight without it. The current release cannot consume YAML directly. The Forest reader needs a common resolved bottom boundary across a stack, so a developed exemption that conflicts with its neighbors is an error. An exact depth clip preserves one terminal layer. Legacy producers, arbitrary uploads, 900x specializations, other regional soils and production hydrology are outside this opt-in.

Review the input contract and replay before packaging the companion. A separate release decision covers packaging, trusted executable admission and a live project run. For rollback, retain or restore the original project and its configuration, including its original data. Never treat an exported .sol as a fresh survey.

## Reviews and release boundary

Security impact is high because this adapter handles run files and invokes a local executable. See the [security review](artifacts/security.md) and [correctness review](artifacts/correctness.md). The local checks include rollback, missing and stale siblings, the selected control path, restrictive permissions, archived projects and cloned projects. Require deployed service-account and job evidence before release. Production images and existing projects are unchanged.

## R9 qualification · 29 December 2026

The [paired project job](artifacts/r9.md) brings API 2 survey products,
Disturbed specialization and typed daily or hourly weather to the GW8
runner in isolation. Keep unclassified and incomplete profiles in review.
See the [tracker](tracker.md) for verification and the release boundary.

## R10 · Disturbed OSS

The [local project guide](artifacts/r10.md) covers creation, weather
choices, the verified export and withdrawal. Read the [contract decision](artifacts/20261230_contract_decision.md),
[security review](artifacts/20261230_security_review.md) and [test record](tracker.md#r10-local-builder-qualification)
before preparing a release. The ordinary application has no candidate
inventory. Retain the separate release gate for executable approval,
unclassified materials, regional sourcing and authenticated operations.
