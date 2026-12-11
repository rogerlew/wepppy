# Palouse Agriculture integration and regional study for WEPP-WQ beta 6

## Outcome

A Palouse Agriculture project can generate the December 10 native inputs from the selected soils and crop managements, run hillslopes and route the watershed. The [December 10 regional study](artifacts/regional/report.md) shows growers how rotation, tillage and fertilizer affect yields, nitrogen remaining for the next crop, runoff and erosion. The approved Forest examples provide reference cases for integration. They cover wheat and do not establish calibration for the entire Palouse catalog.

[Implementation plan](prompts/active/implementation.md) · [Tracker](tracker.md) · [Treatment inventory](artifacts/management-inventory.csv)

## Parameter ownership

| Quantity | Proposed source and runtime destination |
|---|---|
| Rotation, tillage, crops and fertilizer events | Keep stable treatment IDs, management template paths, tillage and the existing phase-specific fertilizer programs in `wepppy/wepp/management/data/palouse_agriculture_map.json`. Use map references when several treatments share a calibration. |
| Crop growth and grain N | Start with the shipped plant definitions. Apply fitted BEINP (biomass produced per unit of energy) to the matching plant in the prepared .man file. Where the fit depends on soil, resolve it by crop and soil at preparation time. CNYLD (fraction of dry grain mass that is N) belongs in the run's WQ crop database. Check shared crop IDs for conflicting overrides. |
| Soil hydraulic properties and chemistry | Package Palouse-specific, versioned lookup data under `wepppy/nodb/mods/palouse_ag/data/`. Seed a project-local snapshot under `palouse_ag/`, following Disturbed's land-use/texture lookup and snapshot workflow. Resolve by actual soil component/profile or a documented texture class and by tillage or crop only for fields that depend on them. Keep measured starting pools separately keyed by site, depth, sample date and units. |
| Denitrification | Store the selected model, stock_rate and soiln_rate in the project/scenario's WQ settings and write them to the hillslope .wq file. Record the selected coefficient and its calibration basis. |
| Soil mineralization | Put the mineralization coefficient cmn in the soil lookup and write it to [parameters] in the appropriate OFE's .chm. Verify any older field called “smn” against its source before mapping it. Release schema 1 uses cmn. |

The management map identifies what is farmed. A single map key runs on four different study soils, and a single soil is reused across many treatments. Keeping soil-specific values with their soil and provenance avoids copying chemical or hydraulic profiles across 32 catalog entries. The lookup should hold only supported overrides. SSURGO remains the source for the underlying physical profile. [ADR-0176](../../adrs/ADR-0176-palouse-soil-crop-calibration.md) records the units, lookup precedence and handling of missing values.

## Scope and acceptance

- Cover every crop management key, including Reduced N and the mixed-tillage pair. Keep stable identifiers and use “legume” in place of “lentil” in public descriptors. Retain the actual species and crop ID for model execution, observation matching and grain conversion.
- Rebuild the study through the normal preparation and reporting paths. Report grain in bu/acre, sediment and dry biomass in US short ton/acre, nutrients in lb/acre and runoff in mm. Include time denominators as applicable.
- Release requires linked evidence for every treatment, prepared files, native output and an auditable comparison with the prior edition. Track any data-limited fit explicitly. The [tracker](tracker.md) records readiness.
- Security impact is low for local model inputs and documentation. Validate TOML paths and retain existing run and scenario access boundaries. Complexity budget is existing controllers, run-local files, model binaries and report tooling.

## December 10 cutover decision

Newly generated and manually supplied .wq and .chm inputs use schema 1 TOML exclusively. Existing positional inputs require regeneration or replacement. Set the default executable in both `palouse-agriculture.cfg` and `palouse-agriculture-mofe.cfg` to `wepp_261210_wqbeta6`. Projects created through either multi-OFE entry point must select the same executable and chemistry schema. All seven presets previously selecting the December 7 hydrology alias select wepp_261210. Historical artifacts and saved project choices remain available for provenance. Compare normal preparation, reporting and native file consumption; verify the dated alias declines chemistry and old positional hosts cannot be selected for WQ execution.
