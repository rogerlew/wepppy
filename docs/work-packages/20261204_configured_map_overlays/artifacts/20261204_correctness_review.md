# Configured overlays design review

Review scope: canonical contract, Palouse consumer and implementation package at base `128bce1f6fcc71e07dc9eb0f771b5450f1db0991`. Implementation verification pending.

## Review findings and dispositions

2026-12-05 00:54 UTC. Two independent read-only reviews compared the draft contract and milestones to the creation paths and both map implementations. The findings below were accepted and incorporated. Design dispositions precede executable implementation evidence.

| Reviewer / severity | Finding | Disposition |
| --- | --- | --- |
| Config / high | The canonical serializer rejects nested lists. | Use parallel flat config lists and pair by index in Ron. Validate the example through the canonical parser and named preset resolver. |
| Config / medium | Legacy creation can accept arbitrary overrides and Ron exceptions map to a generic initialization failure after allocation. | Reserve definitions for trusted preset/defaults, preflight the actual creation modes and verify rejection, retry and cleanup in milestone 1. Include ordinary Builder and stored-copy behavior. |
| Config / high | Egress needs a dedicated review. | Raised triage and linked the [security dispositions](20261204_security_review.md). |
| Maps / medium | The first URL alone does not constrain redirects or referrer disclosure. | Adopt the existing forest-service fetch options. Verify actual requests in milestone 5. |
| Maps / medium | Dashboard rebuilds remove sidebar and legend DOM and suppress stale Roads scenes. | Keep selection by ID across valid redraws, include reference-only legend visibility and respect Roads/batch lifecycle in milestone 4. |
| Maps / medium | Tile coordinate transposition, overzoom and stale asynchronous callbacks could escape a screenshot-only check. | Add asymmetric tile coordinates, no-request checks and delayed-failure tests to milestone 5. |
| Maps / low | Duplicate labels are ambiguous to keyboard and screen-reader users. | Require distinct trimmed labels within the group, preserve ID isolation from existing result labels. |
| Maps / medium | CAF returns 404 outside coverage. | Treat tile-level 204/404 as empty and test service failure separately. Require a successful known-coverage sample for acceptance. |

## Re-review and design checks

2026-12-05 00:56 UTC — Both independent contract reviewers re-read the revisions and confirmed closure of all design findings. The config reviewer verified the ten-pair canonical round trip. The package author also merged the documented example into a temporary copy of the installed Palouse preset, ran the existing named-preset resolver with its real policy, and parsed its emitted config bytes. All documented source fields and all ten ordered label/color pairs matched. This qualifies the example syntax. Run creation, rendering and failure handling await implementation.

## Implementation evidence due

Test absent and empty lists, populated single and multiple sources, missing saved field and malformed configs separately from user actions. On both pages exercise toggles, reload, layer ordering, failed or canceled requests, existing map selection and legends. Compare effective config, fresh disk readback, rendered JSON, fetched image content and visible pixels. Capture revision, served bundle, browser screenshots and observed results before closeout.

## Implementation verdict

2026-12-05 UTC — The independent map reviewer confirmed closure at 406af2158. Changes include a fresh Deck ID per activation, source-specific accessible status, normalized batch mode handling and actual basemap-change assertions. The dual-source Forest smoke passed both map paths, pixel-order, failure isolation and overzoom checks. [Forest evidence](implementation_validation.md)
