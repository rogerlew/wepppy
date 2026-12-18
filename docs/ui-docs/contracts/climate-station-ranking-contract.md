# Climate station ranking and selection

Accepted 2026-12-18. Implementation verified in the task checkout. Deployment pending. See [ADR-0182](../../adrs/ADR-0182-cligen-station-elevation.md).

## Ranking units

Distance ranking uses the watershed centroid and existing distance ordering. US, European and Australian multi-factor searches must compare elevations in meters. A CLIGEN station parameter file (PAR) supplies feet. The bundled SQLite rows preserve this value. Convert that value once by multiplying by 0.3048 at comparison time. Keep fractional meters. Elevation service and terrain raster results already use meters, including the fallback for missing station metadata. Keep the raw public elevation, storage, weights, ties, candidate pools and existing unavailable-data behavior. Never infer units from magnitude. Generated climate (CLI) elevations are meters and do not feed this conversion.

## Selection on refresh

A ranking is a suggestion. Loading, reloading or switching between ranked lists must preserve a nonempty saved CLIGEN station ID, even when its order changes. This applies to distance, US multi-factor, EU and AU lists. Only an explicit station choice changes a populated selection in this workflow. Ranking may refresh cached candidates under existing NoDb locks. A late list read must not change an already selected ranking method or overwrite a newer choice in the browser. Preserve the existing automatic closest-station build path and station-mode POST.

If a writable project has no selection (absent, null or empty), the first successful nonempty search initializes it to the first candidate. A read-only list uses saved data without writing. Preserve the existing lock and error contracts. An empty or failed search must not clear or invent a station. An existing valid station outside the returned shortlist must remain visibly selected, separately from ranked candidates. Use exact catalog identity. A nonempty ID absent from the catalog or a malformed stored value must not be interpolated as markup, silently replaced by the first option or presented as a valid match. Show an unavailable selection and allow correction. Keep unrelated controls available and retain validation on actions.

These rules govern candidate lists, not automatic repair of old state. A historical PAR name is evidence of a prior build, not authority to undo a later choice. Retain existing uploads, locale and capability restrictions, auth and action validation. No change to station input contracts, build APIs, stored schemas, generated files or previously computed runs.

## Acceptance

Replay Mill Creek with the 2015 catalog and recorded centroid, elevation and monthly precipitation. Expect Walla Walla first by distance and Dayton first by multi-factor ranking. Check the meter fallback, each regional consumer, initial choice, explicit reselection, reloading, saved choices outside the shortlist, legacy and unavailable selections, read-only behavior and failure paths. Verify the rendered options and durable state together.
