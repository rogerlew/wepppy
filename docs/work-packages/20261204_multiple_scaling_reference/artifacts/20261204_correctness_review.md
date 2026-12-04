# Correctness review worksheet

Status: pending implementation and independent review. Base revision and proposed contract are in the [decision record](20261204_contract_decision.md).

| User or project state | Evidence required |
| --- | --- |
| First upload or legacy run with no stored field | Centroid selection on render and valid baseline hillslope files |
| Existing climate with saved file location | Reload and explicit re-upload use the intended header coordinates |
| Valid station outside watershed, inside PRISM coverage | Independently sampled normals match the published records |
| Valid extreme gradient | Both reference choices yield parseable weather with actionable diagnostics |
| Missing data, unusable coordinate or malformed selection | Actionable error and the previous usable climate still accessible |
| Irrelevant spatial mode or dataset | Existing accepted workflow completes |
| Retry after partial revision | Every published hillslope belongs to the successful upload |

At closeout capture the submitted multipart request, reloaded NoDb choice, sampled normals, written hillslope rows, prepared WEPP input, fresh output and user-visible report. Verify the help link lands on the intended heading. Record reviewer, revisions, findings, dispositions and remaining environmental limits here. The [daily probe](synthetic-results.md) is preliminary evidence at the writer boundary.
