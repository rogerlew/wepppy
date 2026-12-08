# Palouse fallow rotation tillage treatments

[Revision 6 interpretation](artifacts/revision6/interpretation.md) · [Revision 6 regional report](artifacts/revision6/regional/report.md) · [Revision 5 study](artifacts/study-report.md) · [Independent agronomy review](artifacts/agronomy-review.md) · [Regional qualification](artifacts/final/regional/report.md)

Provide mulch and conventional tillage for each existing two-, three- and five-fallow calendar, each with Reference and Reduced N. A grower can select them through Landuse and compare them through Agriculture scenarios. The geographic classifier continues assigning the original treatment keys. The [rotation contract](../../schemas/palouse-agriculture-rotations.md) and [parameterization decision](../../adrs/ADR-0174-palouse-fallow-tillage.md) govern these inputs.

Validate the six physical management files and twelve catalog entries through the production path, qualify matched regional treatment groups and publish a revised report. Obtain an independent agronomic review of actual operations and results. Security impact is low; the change adds data to the existing project-scoped catalog and uses the existing isolated study harness. Complexity budget is six vendor-format decks, twelve catalog rows and extensions to the existing qualification tools. No new runtime service.
