# ADR-0167: Multiple climate reference location

Status: Accepted
Date: 2026-12-04

## Decision and provenance

In the 2026-12-04 operator conversation (Pacific time), Roger requested and authorized implementation of an optional uploaded climate reference location. Codex implements the decision. Anurag supplied the IDEQ valley-station use case.

## Parameterization and alternatives

For eligible Multiple uploads, the modeler may substitute the station's PRISM normals for the centroid normals in the precipitation ratio and separate Celsius temperature offsets. Centroid remains the default. A file already adjusted to the watershed can keep the existing reference. Clamping the station to the watershed range would discard physically meaningful gradients. A separate kernel mode would duplicate arithmetic. Preserve existing daily floors, reject undefined breakpoint ratios, and report observed effects without a calibrated numerical quality threshold.

## Evidence, risk and rollback

The [synthetic probe](../work-packages/20261204_multiple_scaling_reference/artifacts/synthetic-results.md) demonstrates amplification, temperature repair and malformed extreme output. Verify generated files before publication. Select centroid and re-upload to reproduce the legacy reference on valid inputs. See the [contract](../schemas/climate-precipitation-scaling-contract.md#multiple-scaling-reference-location).
