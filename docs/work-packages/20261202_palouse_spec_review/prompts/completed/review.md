# Review the Palouse Agriculture MVP

## Purpose and milestones

1. Compare the draft to the current Landuse, Omni, WEPP-WQ and report entry points. Verify material mismatches independently of the initial drafting process.
2. Reconcile findings into the draft. Keep provisional scientific choices visible and identify acceptance evidence an implementer can obtain from a mixed-cropland parent and two child scenarios.
3. From the repository, run `wctl doc-lint --path <changed-document>` and `git diff --check`, then report which questions still need a decision or runtime evidence.

## Progress

- [x] 2026-12-02 20:58 UTC. Dispatched runtime, agronomy and workflow reviews and began source verification.
- [x] 2026-12-02 21:01 UTC. Reconciled the three reviews and added cases for the initial classification, crop calendar, chemistry execution, and downstream results.

## Surprises & Discoveries

The generic raster classifier also handles user uploads. A cloned Omni child can inherit a parent's saved WEPP-WQ controls.

## Decision Log

Keep implementation and deployment out of the specification review. Use the existing selectors and scenario workspace. Seek generated-input and result evidence when implementation begins.

## Outcomes & Retrospective

The [tracker](../../tracker.md) records the verified findings, dispositions and open scientific inputs. The three reviews covered the current code and primary evidence. A working Palouse interface still needs implementation and end-to-end verification.
