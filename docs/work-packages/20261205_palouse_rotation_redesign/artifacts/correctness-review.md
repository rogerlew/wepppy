# Palouse rotation redesign correctness review

Status: pending implementation. Reviewer, revision, environment and UTC date to be recorded at review.

| User-visible case | Expected result | Evidence |
| --- | --- | --- |
| Generic 82 with unique watershed winner, tie or no coverage | Correct family on all generic hillslopes; annual fallback for tie or no votes; visible reason | Pending |
| Explicit upload keys, no generic crop, or mixed cover | Preserve explicit crops and pasture; apply watershed default only to generic cropland | Pending |
| Annual, two-fallow, three-fallow and alternating schedules | Expected phase order, dated autumn seeding and correct fallows over ten harvest years | Pending |
| Reference versus reduced cereal N | Same physical calendar and non-N inputs, distinct intended cereal N, correct receiving harvest and costs | Pending |
| Class edit, hillslope edit, reload, rebuild and Omni | Trace effective assignments and original footprint through native outputs and reports | Pending |

Record observed behavior, artifact paths, severity, disposition and recheck for each finding. Check real run status and partial-state behavior on failure. Close medium/high findings before release.
