# WEPP feature lineage research plan

## Purpose and context

Readers need a cited history of WEPP source variants and feature transfers, centered on the user-supplied WEPP-UI -> groundwater/baseflow -> WEPP-Forest lineage. A variant is a distinct computational implementation, including coupled models; an interface alone is not a variant. The worktree is `/Users/roger/src/wepppy-worktrees/wepp-feature-lineage`, branch `docs/wepp-feature-lineage`. Durable scope and sources are in `docs/wepp-feature-lineage/research-brief.md`.

## Progress

- [x] (2026-12-08 00:56 UTC) Prepared research brief and fetched-master worktree.
- [x] (2026-12-08 00:56 UTC) Read dissertation methods, acknowledgments, evaluation, and input specifications.
- [x] (2026-12-08 UTC) Archived unchanged dissertation; authored detailed summary, funding record, bibliography, and provenance.
- [x] (2026-12-08 UTC) Validated PDF byte identity, 315-page readback, critical-page rendering, and 31 local links/anchors.
- [x] (2026-12-08 UTC) Prepared local commit after inspecting all nine staged paths and the matching LFS SHA-256 pointer.
- [ ] Complete broader variant inventory and forest-centered source/feature/funding investigation.

## Plan of work and milestones

The first milestone archives `/Users/roger/Downloads/wepp-wtm-file_0ca39514.pdf` as `docs/wepp-feature-lineage/references/oztekin-2000-wepp-wtm-dissertation.pdf`. Write provenance and checksum metadata, a consolidated `references.md`, and `variants/wepp-wtm.md`. Cover source files, hourly water balance, runoff, drainage/subirrigation, water table, capillary rise, root/ET choices, input changes, evaluation, limitations, people, institutions, financial supporters, and availability. Use the dissertation's printed page numbers with PDF page anchors; printed Arabic page n is PDF page n+25. Source code has not been recovered, so describe changes as dissertation-reported.

The next milestone builds a provisional inventory before filling in all variants. Use the agreed eight-part outline in the package. Audit source and publications for each forest-lineage stage and feature transfer, then add people and funding records and cited Mermaid diagrams. Solid incorporation arrows require evidence; user assumptions and conceptual influence must be identified separately. Do not treat a Flanagan coauthorship as proof of inclusion in a particular released binary.

## Concrete steps and validation

Work only in this task worktree. Copy the PDF without modifying it; compare SHA-256 with the supplied file and run `pdfinfo`. Use `pdftotext` for reading and `pdftoppm` for critical scanned pages. Compare citations against complete sections, including evaluation limitations. Run `wctl doc-lint --path docs/wepp-feature-lineage` if available and record unavailability honestly. Check local Markdown links, whitespace, and the staged file list. Inspect the staged PDF for a Git LFS pointer with the original SHA-256, then create a local documentation commit. No push is requested for this milestone.

Acceptance for this milestone is a reader-accessible detailed summary, full reference entry, unchanged 315-page dissertation archive, and commit containing only research files and tracking updates. No model execution tests are required because no model code changes.

## Surprises & Discoveries

The filesystem has a pre-existing case-collision artifact unrelated to this task; never stage it. Appendix L uses inconsistent switch conventions and appears to contradict itself for upward-flux input. The root-depth prose may also require source clarification. Preserve these uncertainties rather than invent executable semantics.

## Decision Log

On 2026-12-08 UTC, archive the user-provided dissertation unchanged with its existing notices and bibliographic provenance. Record funding only at the scope supported by its acknowledgment. Separate original-model evaluation, WEPP-WTM evaluation, and DRAINMOD modifications. This avoids transferring results or credit between distinct implementations.

## Outcomes & Retrospective

Immediate archival and summary deliverables are complete locally. The source archive matches SHA-256 `ff8ed70f3f5f7a104439c18444b62d13725df69530a0f82de515a65f5c04ffc9`. Link/anchor and whitespace checks passed. Documentation lint could not run because the host interpreter lacks `typer`. Full lineage research is not complete.

## Idempotence, recovery, and dependencies

Use existing Python, Poppler, Git, and Git LFS. Recopy only the task archive if checksum verification fails. Do not reset other files or worktrees. Stage explicit paths rather than the entire checkout. No new services or dependencies are required.

Revision: 2026-12-08 UTC, initial plan for the accepted lineage scope and immediate WEPP-WTM archival milestone.
