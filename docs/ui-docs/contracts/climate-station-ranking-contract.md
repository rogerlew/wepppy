# Climate station ranking and selection

Accepted 2026-12-18. Implementation verified in the task checkout. Deployment pending. See [ADR-0182](../../adrs/ADR-0182-cligen-station-elevation.md).

## Ranking units

Distance ranking uses the watershed centroid and existing distance ordering. US, European and Australian multi-factor searches must compare elevations in meters. A CLIGEN station parameter file (PAR) supplies feet. The bundled SQLite rows preserve this value. Convert that value once by multiplying by 0.3048 at comparison time. Keep fractional meters. Terrain samples use meters. Treat a missing or nonfinite station elevation as unavailable. Keep the raw public elevation, storage, weights, ties, candidate pools and existing unavailable-data behavior. Never infer units from magnitude. Generated climate (CLI) elevations are meters and do not feed this conversion.

## Selection on refresh

A ranking is a suggestion. Loading, reloading or switching between ranked lists must preserve a nonempty saved CLIGEN station ID, even when its order changes. This applies to distance, US multi-factor, EU and AU lists. Only an explicit station choice changes a populated selection in this workflow. Ranking may refresh cached candidates under existing NoDb locks. A late list read must not change an already selected ranking method or overwrite a newer choice in the browser. Preserve the existing automatic closest-station build path and station-mode POST.

If a writable project has no selection (absent, null or empty), the first successful nonempty search initializes it to the first candidate. A read-only list uses saved data without writing. Preserve the existing lock and error contracts. An empty or failed search must not clear or invent a station. An existing valid station outside the returned shortlist must remain visibly selected, separately from ranked candidates. Use exact catalog identity. A nonempty ID absent from the catalog or a malformed stored value must not be interpolated as markup, silently replaced by the first option or presented as a valid match. Show an unavailable selection and allow correction. Keep unrelated controls available and retain validation on actions.

These rules govern candidate lists, not automatic repair of old state. A historical PAR name is evidence of a prior build, not authority to undo a later choice. Retain existing uploads, locale and capability restrictions, auth and action validation. Keep station input contracts, build APIs, generated files and previously computed runs unchanged. The sole additional stored field is the optional private Climate observation below.

## Page-local reuse

Verified locally on Forest. Deployment pending. Within one mounted Climate control, identical overlapping station list reads share a request. Reuse successful distance, multi-factor, EU and AU lists by run URL and method while the selected station still matches. This avoids repeating the same search when switching methods. The server returns selection-specific markup and can initialize the first station. Require an explicit enabled server selection with a nonempty ID and at least two options for completed reuse. A single option may be the saved station alone. Keep every station-mode POST, current selection and list completion behavior. Preserve explicit fresh reads. Auto and user-defined modes perform no ranking.

Discard pending and completed entries on explicit station changes, dataset changes, local watershed rebuilds and climate build or upload completion. Superseded responses must never overwrite newer choices or repopulate invalidated entries. Empty, failed or unavailable results must allow a fresh search. Keep rendered station lists in page memory only. Reloading starts fresh. Edits in other tabs still require reloading for a consistent view.

## Server-side search

Verified locally on Forest. Deployment pending. Reuse immutable catalog data while the source file is unchanged. Keep query-specific station objects independent. Preserve the scalar distance, catalog order in ties and all ranking rules. Identical populated results with a saved choice can skip rewriting Climate. Preserve existing write locks, access checks and mode initialization.

Use only local elevation inputs per [ADR-0189](../../adrs/ADR-0189-local-station-terrain.md). US Climate Options projects the centroid into the current Ron DEM and samples its containing cell on each ranking. Accept finite values including zero and negatives in a single unscaled meter band (unlabeled project DEMs use meters). Missing, unreadable, unprojectable, out-of-bounds, masked, NoData, nonfinite or unsupported terrain gives an unavailable elevation. Direct US CLIGEN searches without an observation use the same unavailable case. Preserve existing stable ordering for tied unavailable differences and retain PRISM. No regional search fetches missing station metadata.

Climate may reuse a successful observation only for the exact centroid, explicit source `dem`, identical finite current terrain elevation and twelve finite nonnegative PRISM monthly values in inches. Reject booleans and require age in [0, 3600) seconds. Ignore legacy, incomplete and mismatched entries. Never cache unavailable inputs. Recompute with current catalog and station files. Persist valid fresh observations in the optional private `_station_search_observation` under lock even when recommendations match.

## Acceptance

Replay Mill Creek with the 2015 catalog and recorded centroid, elevation and monthly precipitation. Expect Walla Walla first by distance and Dayton first by multi-factor ranking. Check unavailable inputs, each regional consumer, initial choice, explicit reselection, reloading, saved choices outside the shortlist, legacy and unavailable selections, read-only behavior and failure paths. Verify the rendered options and durable state together.
