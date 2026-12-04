# Proposed contract checkpoint

Starting implementation revision: `3ad0b3307cf688bf703cc9e32773cbf4091c39d2`. On 2026-12-04 the operator requested the two labels and default below, a User Summary section link, WEPPpy ownership of monthly inputs and an investigation of both choices. This is a feature request plus an independently observed writer defect. Detailed validation and warning policies below are proposals pending contract review.

## Intended behavior

Show **Multiple Scaling Reference Location** under Advanced Options for an eligible Multiple user-defined upload. Offer **Watershed Centroid** (default) and **Climate File Location**. Place a descriptive help link beside the control using the existing usersum_doc_link helper with section “Multiple Scaling Reference Location”. Upload starts the revision, so the selection must be available before the user uploads. A later selection applies on the next explicit upload/revision. Keep the independent precipitation multiplier and its order of operations.

Proposed field: `multiple_scaling_reference_location`, with values `watershed_centroid` and `climate_file_location`. Resolve a missing stored field in new and legacy runs as centroid. Render a previously saved choice on reload. For a legacy upload request omitting the field use the existing centroid behavior. Treat explicit empty or unknown submitted values on eligible requests as invalid. Irrelevant controls should be disabled or omitted and have no effect on other workflows. Preserve existing capability and locale restrictions.

WEPPpy resolves the reference to the watershed centroid or the uploaded header longitude and latitude. For each calendar month use hillslope PRISM precipitation divided by reference PRISM precipitation, and separate hillslope-minus-reference Tmax and Tmin offsets in degrees Celsius. Match source units, PRISM vintage, grid registration and sampling method at reference and targets. Preserve the existing centroid result for valid legacy inputs. Obtain all twelve values for each variable at an outside station using data covering that coordinate. Never substitute a watershed edge pixel or silently fall back to centroid. wepppyo3 receives numeric arrays. Selection, coordinates, dataset access and user messaging belong in WEPPpy.

## Safeguards and evidence to ratify

Reject unusable coordinates for the selected reference, missing bands, masked or nonfinite normals, negative precipitation, invalid temperature ordering and unreadable output explicitly before replacing a working climate. Test zero and near-zero precipitation separately in both writers. Evaluate an explicit zero-denominator error against current daily flooring and breakpoint behavior before codifying any change. Zero target precipitation with a positive reference is a separate case. A valid station outside the watershed range alone warrants no failure.

For both modes retain reference coordinates, source and units, affected month and hillslope, raw normals, ratio and temperature offsets. Explore warning candidates using effective storm depth and intensity, wet days rounded to zero, freezing crossings, temperature-order repair frequency and retained dewpoint above revised temperature. Show users a concise summary with the affected hillslope/month and magnitude. Keep invalid serialization a hard error. Assess warning frequency on plausible cases before adopting numerical thresholds, automatic caps or any change to valid weather. Document any adopted formula, threshold, unit conversion or fallback change in a parameterization ADR.

## Canonical promotion and review

Amend the applicable climate domain contract and reference it from the upload/state contract as needed. Start with `docs/schemas/climate-precipitation-scaling-contract.md`, `docs/schemas/rq-controller-state-contract.md` (upload authority), `docs/ui-docs/controller-contract.md`, and the existing upload endpoint schema. Check the PRISM historic contract for mode overlap. Preserve canonical RQ errors and NoDb persistence/rollback. Resolve omission after a saved file-location choice, field exposure, diagnostic destination and zero policy explicitly at checkpoint. Record two independent read-only reviews and their dispositions and commit the ratified contract as a standalone ancestor before runtime edits.

## Execution checkpoint

The operator directed execution of the package on 2026-12-04 UTC. The normative resolution is in docs/schemas/climate-precipitation-scaling-contract.md under Multiple Scaling Reference Location and docs/schemas/rq-controller-state-contract.md under User-defined Multiple climate upload reference. Omitted means centroid even after a file-location upload. Preserve the established daily floor, reject a breakpoint zero denominator and report objective anomalies in the climate report. Availability follows the existing Multiple upload path.
