# Correctness and user experience review

DHS-1, 2026-12-24 UTC. Pending implementation and independent review. The target outcome is an automatically refreshed map and accurate statistics without loss of the original report.

## Coverage and error policy

| Boundary | Acceptance evidence required |
| --- | --- |
| GeoJSON | Real authorized reader sees absence, then a valid file. Empty FeatureCollection succeeds. Invalid JSON, denial and unrelated 404 fail without retries. |
| Map controllers | Build and abstraction-only completion, duplicates, delayed visibility, exhausted waits, supersession, ordinary loads, channel pass and outlet checks. |
| Report | Real Parquet and legacy summaries. Verify exact edges, mean, median, counts, rounding, distribution denominators, single and multiple OFE projects. |
| Availability | Missing, empty, incomplete or malformed supplementary inputs preserve unrelated output and controls. |
| Artifacts | Read generated data, render actual fragment, inspect browser and map requests. Retain evidence of the loaded bundle and avoid production writes. |

## Findings and verdict

Pending. No deployment or repair claim.
