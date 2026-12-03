# Palouse Agriculture correctness review

**Review status** — Pending implementation. Reviewer, candidate commit, run IDs, evidence and verdict will be recorded here. The completed specification review supplies design findings. This review evaluates the resulting interface. [Specification findings](../../20261202_palouse_spec_review/tracker.md)

| User action or state | Required observation |
| --- | --- |
| Create and delineate | Authorized caller launches the WBT beta, the boundary accepts contact, and a disjoint extent fails. |
| Build and edit | Corrected raster changes the original footprint. Bulk and individual edits change the current assignments. An empty footprint survives reload and stale provenance requires a rebuild. |
| Prepare a mixed parent | Follow the selected keys to the consumed management, soil and chemistry files. Crop and pasture on one map unit can share a soil. Only the current crop assignment gets a manifest. |
| Run a rotation | Match seed-relative dates, product mass and receiving crop across the rotation boundary. Check equivalent tillage, explicit zero-input phases, the native fertilizer-N budget and fresh daily output. |
| Compare children and retry | Both children target the same original cropland. Verify comparable IDs, units and dates, regenerated missing output and independent parent/sibling files. |
| Open an older project | Manual beta controls still work. A legacy mapping or missing crop program cannot start a Palouse run with the wrong rotation. |

Record the result of each case, the artifact path and value that demonstrate it, severity and disposition for each finding, and the independent reviewer’s sign-off. [Full acceptance cases](../../../schemas/palouse-agriculture-mvp.md#mvp-acceptance)
