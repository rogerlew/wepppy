# ADR-0184: Independent pollutant tracer examples

Status: Accepted
Date: 2026-12-19

## Context

The previous application offers no Forest v1 tracer list. Site measurements are sparse. Modelers need reproducible examples to explore transport and a way to substitute field data.

## Decision

Use catalog revision 1. Start disabled with an empty list. Only deliberate selection supplies the four editable values below. Custom starts blank. Retain the exact values, ID, name and provenance with each run. No changes to solver equations, legacy coefficients or WEPP-WQ.

## Decision Provenance

- Decision venue and date: WEPPpy planning conversation, 2026-12-19 UTC, D3 recorded at 19:13 and execution approved at 19:20.
- Participants present: project operator and Codex.
- Decision owner: project operator.
- Implementer: Codex.

## Change Summary

| ID and reporting basis | Surface mg/L | Lateral including tile mg/L | Baseflow mg/L | Dry sediment mg/kg |
| --- | ---: | ---: | ---: | ---: |
| TP · Total phosphorus as P | 0.003 | 0.004 | 0.005 | 1000 |
| NO3_N · Nitrate as N | 0.5 | 1.2 | 0.8 | 0 |
| NH4_N · Ammonium as N | 0.32 | 0.07 | 0 | 0 |
| PO4_P · Phosphate as P | 0.09 | 0.01 | 0 | 0 |
| Ca · Calcium | 12 | 55 | 0 | 0 |
| Cl · Chloride | 8 | 30 | 0 | 0 |
| Mg · Magnesium | 2 | 16 | 0 | 0 |
| K · Potassium | 7 | 11 | 0 | 0 |
| Na · Sodium | 4 | 28 | 0 | 0 |
| SO4_S · Sulfate as S | 7 | 76 | 0 | 0 |
| As · Arsenic | 0 | 0 | 0 | 1.75 |
| Cd · Cadmium | 0 | 0 | 0 | 0.135 |
| Cr · Chromium | 0 | 0 | 0 | 36.8 |
| Cu · Copper | 0 | 0 | 0 | 24.3 |
| Fe · Iron | 0 | 0 | 0 | 37700 |
| Mn · Manganese | 0 | 0 | 0 | 812.5 |
| Ni · Nickel | 0 | 0 | 0 | 16.8 |
| Pb · Lead | 0 | 0 | 0 | 27.7 |
| Zn · Zinc | 0 | 0 | 0 | 78.15 |

## How to interpret the tracers

Pollutants uses a reduced-order tracer model. For each constituent, WEPP multiplies the water volume or dry sediment mass leaving a hillslope by the concentration for that pathway, then routes the resulting load. Each row answers a separate transport question. The model does not simulate biogeochemical reactions, convert one constituent into another or constrain them to a shared nutrient pool.

A row's total combines its water and sediment loads. Compare rows separately. For example, total phosphorus already includes phosphate. Adding those two rows would count some phosphorus twice.

## What the values represent

**Two solver examples.** TP and NO3_N reproduce the [released example](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/e4f806c7d790bd99fc71e43e85ade665824242ae/examples/run-files/pollutants.toml). TP demonstrates transport through both water and sediment. Treat the water fields as the dissolved fraction. Entering a whole-water concentration there and adding a particulate contribution can count the same mass twice. The PO4_P example comes from a separate study. Its runoff and lateral concentrations are 30 and 2.5 times the corresponding TP water values. You can run both as independent tracers. To interpret them as fractions of the same site’s phosphorus budget, supply measurements from a common sampling program and check their consistency.

**Eight water examples.** For NH4_N through SO4_S, take the two concentration columns from [Table 2, Field 14AC in northern Sweden](https://doi.org/10.1002/jeq2.20413). Use the surface runoff column for surface flow and subsurface drainage as a proxy for lateral flow including tile. The source lists drainage first. Use mg/L, avoiding the adjacent annual load columns. The monitoring periods were 1988–2010 for ammonium and the six ions and 1994–2020 for phosphate. The 8 ha agricultural field at Röbäcksdalen is one setting. The mapping to WEPP flow paths is approximate. These examples exclude baseflow and sediment contributions.

**Nine sediment examples.** For As through Zn, use the median bulk burned soil concentration for wildland samples from the [2009 Station Fire in southern California](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0153372). The [S4 workbook](https://doi.org/10.1371/journal.pone.0153372.s004) reports soil in mg/kg. Burned soil is a proxy for dry exported sediment. The values omit ash, particle enrichment, dissolved releases and differences in chemical form. They cannot establish toxicity, bioavailability or a stream exposure limit. All three water pathways are excluded.

To reproduce those medians, open the `S4 ash and soil` worksheet and filter column B to `burned soil` and E to `Wildland`. The 18 records are rows 35–52. Take the mean of the ninth and tenth sorted values in each column H through M and O through Q. The central arsenic pair is 1.6 and 1.9 mg/kg, above the low-end reporting limit. Keep rounding consistent with the table. The downloaded workbook SHA-256 is `4a7671eff8bf9e3843a617e5dd2fcf17fb365b4fdb9a309e278666793a3d493d`.

## Using measurements

Use the same mass basis across pathways. For instance, nitrate as N reports the nitrogen mass alone. A zero tells the solver to exclude a pathway. A blank concentration still needs a decision. Custom starts blank and requires an ID, a name with the reporting basis and four concentrations when enabled. Use local water measurements matched to each flow path and analyze the dry sediment that leaves the hillslope. Document the sampling period and variation. A value sampled at the watershed outlet can already include channel mixing and storage.

## Rationale and alternatives considered

Blank-only entry makes the model difficult to try. Applying a universal starting mixture silently would imply a site calibration. Forcing agreement between the two independent phosphorus examples would imply a shared chemistry budget. Keep both selectable and explain the overlap.

## Consequences and evidence

Review revisions to this catalog as parameter changes. The [native replay](../work-packages/20261219_pollutants/artifacts/evidence.md#independent-tracers) checks independent transport. Compare submitted results against local measurements before interpreting a site's loads.

## Risk and rollback notes

If coefficients, analyte bases or source mappings prove incorrect, withdraw the affected example from new selections, preserve executed snapshots and flag affected studies for recalibration. Switching off restores ordinary execution after protecting spatial edits under [POL-01](../schemas/wepp-pollutants-contract.md).
