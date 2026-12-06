# Rotation redesign tracker

## Progress

- [x] 2026-12-05 UTC — Recorded design, beta compatibility scope and differences from the operating MVP.
- [ ] Inventory candidate records and catalog consumers. Next evidence request: field/year sequence, tillage and fertilizer records for one two-fallow and one three-fallow decade.
- [ ] Document source-backed operations, local reference nutrient budgets and reduced-N basis. Disposition each candidate combination.
- [ ] Implement explicit generic-cropland assignment and catalog resolution across all consumers.
- [ ] Qualify generated calendars, native results, reports and visible selection behavior. Complete independent correctness review.

- [x] Qualified the operating wheat/barley/fallow reference-N tillage treatments across 36 cases. [Regional results](../20261205_palouse_tillage_validation/artifacts/qualification/regional-20261206/README.md)

## Decisions and open evidence

The three groups describe representative fallow frequencies; the middle group contains two distinct physical schedules. Old beta keys and default rates may be replaced. Crop-specific records take precedence over a tillage label. The exact occasional-fallow sequences, qualifying tillage variants, numerical nutrient rates and reductions remain open. [Scientific and UX contract](../../schemas/palouse-agriculture-rotations.md)

Retain an evidence table per candidate with field/trial location, years, predecessor, crop, tillage implement/date, fertilizer product/rate/date/placement, source and evidence gaps. Keep documented zero inputs distinct from unknowns. Treat one phase passing as evidence for that phase only. Store shareable records or source citations, and avoid publishing private field identifiers.

2026-12-05 UTC — Owner selected watershed pixel aggregation and requested Git LFS for the source GeoTIFF. Plan a PalouseAg NoDb controller using the existing Palouse Agriculture group. The new contract supersedes the manual class-82 selection proposal. Runtime implementation remains open.

2026-12-05 — Implemented and tested the single-OFE tillage conductivity join. The [parameterization ADR](../../adrs/ADR-0170-palouse-tillage-conductivity.md) records the field study, Rust/WEPP parity run, assumptions and rollback. Paired native release packaging and regional field qualification remain open.

2026-12-05 UTC — The [tillage validation scaffold](../20261205_palouse_tillage_validation/package.md) owns production-path qualification of the current rotation. Candidate fixture runs have no release acceptance status.
