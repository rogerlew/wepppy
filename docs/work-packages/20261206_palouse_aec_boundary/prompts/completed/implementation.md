# Implement the CAF regional boundary

## Purpose and progress

A project creator should see the same regional outline that validates a processing extent. On 2026-12-06 UTC the geographic contract was written before changing the asset.

## Decision log

Use the existing configured asset URL so the map and the backend resolve one geometry. Derive the envelope offline from the pinned raster and simplify outwards to preserve eligibility along the edge.

## Implementation and validation

Compute the convex hull from full selected cell footprints on the source grid. Reproject for the map, simplify, verify containment and size, then publish one GeoJSON ring. Test reproducible generation against the source and exercise a newly eligible extent and an outside extent through channel validation. Render the Palouse run bootstrap and lint touched documentation.

## Surprises and discoveries

The configured URL contains the legacy geographic name. Keep the URL stable and update the asset metadata and display label.

## Outcomes and retrospective

Completed locally on 2026-12-06 UTC. The published ring has 20 vertices and passed the containment and area checks. All 17 selected route-render and channel-validation tests passed. See the package tracker for reproduction.
