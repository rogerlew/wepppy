# Keep ESDAC projects open across soil settings reloads

## Purpose and context

A project page must open even when the saved soil editor cannot supply usable inputs. In wepppy/nodb/core/soils.py, global text replacements for legacy soil summaries rename fields of a different setting. The strict reader raises when wepppy/weppcloud/templates/controls/soil_pure.htm accesses that setting. The editor and other panels become inaccessible.

## Progress

- [x] 2026-12-16 00:25 UTC. Identified the rewrite and verified the one-project repair.
- [ ] Review and commit the decision before implementation.
- [ ] Reproduce disk and rendering failures, correct both and verify the results.

## Surprises & Discoveries

The two renamed keys were already durable on wepp1. A canonical rewrite alone would fail again on cold read.

## Decision Log

2026-12-16 UTC. Preserve the original numeric values and distinguish invalid data from absence. Keep build validation strict. Generic exception handling would mask unrelated failures.

## Plan of work and acceptance

From the repository root, follow artifacts/20261215_contract_decision.md in this package. First test the actual Soils decoder and Flask rendering, then localize legacy renames and present correction in the editor. Run wctl run-pytest on the affected NoDb, route, and soil admission tests and run broad preflight. Verify HTML for both normal and malformed profiles, persisted keys after reload and no change to request validation. Run wctl doc-lint on changed documents. Tests use disposable directories and are repeatable. Revert the code commit to withdraw the candidate without modifying projects. No deployment is part of this plan.

## Outcomes & Retrospective

Production project access restored at the template boundary. Candidate verification pending.

Initial plan recorded after project recovery to separate the operational fix from source changes.
