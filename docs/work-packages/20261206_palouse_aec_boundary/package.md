# Palouse Agriculture regional boundary

Replace the EPA Palouse Hills outline with the regional envelope of six rainfed cropping classes in the CAF Agroecological classes (2017) raster. A project creator can see the eligible region on the run map and use the same boundary when building channels.

The [geographic boundary contract](../../schemas/palouse-agriculture-mvp.md#geographic-boundary) defines class codes, simplification and acceptance. Deliver one reproducible static GeoJSON, source and output checks, updated map text and scoped test results. Complexity budget is one offline generator and the existing map and channel paths. Security impact is low. The geographic gate deliberately admits additional locations under the existing feature entitlement. No additional security review is required.

## Deliverables

[Comparison map](artifacts/boundary.png) · [Geometry and user-visible behavior](artifacts/20261206_correctness_review.md) · [Validation tracker](tracker.md)

Completed and validated locally on 2026-12-06 UTC.
