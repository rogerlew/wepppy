# Keep ESDAC projects open across soil settings reloads

## Purpose and context

A project page must open even when the saved soil editor cannot supply usable inputs. In wepppy/nodb/core/soils.py, global text replacements for legacy soil summaries rename fields of a different setting. The strict reader raises when wepppy/weppcloud/templates/controls/soil_pure.htm accesses that setting. The editor and other panels become inaccessible.

## Progress

- [x] 2026-12-16 00:25 UTC. Identified the rewrite and verified the one-project repair.
- [x] 2026-12-16 00:27 UTC. Ratified the page and legacy profile rules in ce699cf81 before code edits.
- [x] 2026-12-16 00:35 UTC. Reproduced both failures and committed the reviewed correction in 514eef518.
- [x] 2026-12-16 00:37 UTC. Verified the committed tree with 578 passing Python tests and documented broad preflight limits.

## Surprises & Discoveries

The two renamed keys were already durable on wepp1. A canonical rewrite alone would fail again on cold read.

## Decision Log

2026-12-16 UTC. Preserve the original numeric values and distinguish invalid data from absence. Keep build validation strict. Generic exception handling would mask unrelated failures.

## Plan of work and acceptance

From the repository root, follow artifacts/20261215_contract_decision.md in this package. First test the actual Soils decoder and Flask rendering, then localize legacy renames and present correction in the editor. Run wctl run-pytest on the affected NoDb, route, and soil admission tests and run broad preflight. Verify HTML for both normal and malformed profiles, persisted keys after reload and no change to request validation. Run wctl doc-lint on changed documents. Tests use disposable directories and are repeatable. Revert the code commit to withdraw the candidate without modifying projects. No deployment is part of this plan.

## Outcomes & Retrospective

Production project access restored at the template boundary. Local implementation verified. See the package tracker for test commands and the missing native parsers and database import that prevent a full-suite claim.

Initial plan recorded after project recovery to separate the operational fix from source changes.

Revision at 00:36 UTC. Chromium exposed narrow-screen overflow. Reused the mobile layout of the feature access fields within the ESDAC fieldset and verified the actual blank controls on desktop and phone widths. A second independent look at the final wording confirmed it describes the failure at page load and avoids implying a later correction failed.

Closed locally at 00:37 UTC after the repeat run verified the committed source. Production rollout remains separate.
