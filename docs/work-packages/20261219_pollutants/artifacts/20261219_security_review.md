# Pollutants security triage

**19 December 2026 UTC · POL-01 · High impact for production · Hold**

The package author prepared this triage from the [planning reviews](20261219_review.md) at `654815500b4d21a5c30a3289eb40cc30b7bbcbd6`. The offline exercise has no deployed attack surface. The proposed [integration](20261219_contract_decision.md) handles requests, prepared Git files, queued work and output queries. The [security gate](../../README.md#security-review-gate) requires a dedicated independent review of those changes. No production reviewer has signed off. Use the [security template](../../../prompt_templates/security_review_template.md) and separate [correctness template](../../../prompt_templates/correctness_review_template.md) at implementation review.

## Trust boundaries and open checks

Assume untrusted browser data, saved values, prepared files, filenames and report selectors. The authorized project, installed pair, trusted prepared controls, mapping and application-owned receipt establish scope. Keep existing authorization, CSRF, lease and queue topology. No new egress or secrets.

| ID | Priority and surface | Required evidence before release | State |
| --- | --- | --- | --- |
| S1 | High · Submission and worker | Direct requests for one and many rows, hostile shapes, wrong roles, stale leases, callback replay, queued changes and unsupported combinations. Prove no unauthorized mutation or cleanup. | Open |
| S2 | High · Prepared files | Real push and checkout, missing panel, changed ref, path collision with WQ, link escape, dirty data and protected controls. Prove committed coefficient edits succeed and an unexpected checkout cannot replace a valid generation. | Open |
| S3 | High · Report and map access | Exercise authorized parent, scenario and contrast reads including selected hill sources, unauthorized sibling and cross-project reads, cache separation, invalid scope, stale generations and parameterized filters. Use names with markup, quotes and Unicode. Require text-only display and no data leakage. | Open |
| S4 | Medium · Workload | Profile large panels and repeated queries against current request, Git and worker budgets. Verify rejection preserves the last accepted settings. | Open |

## Valid states and verdict

Verify the real reader and page with absent settings, empty disabled lists, unfinished disabled drafts, populated lists, read-only access, supported legacy selection, stale optional state and hostile inputs. Keep unrelated reports and controls usable. Test direct filesystem, persistence and query boundaries without mocks. Record the final implementation revision, independent reviewers, test artifacts, dispositions and post-fix confirmation here. Three high and one medium checks remain open. No risk acceptance or production release is proposed.
