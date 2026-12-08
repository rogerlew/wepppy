# WEPP feature lineage tracker

Last updated: 2026-12-08 00:56 UTC. Status: active research; security impact none.

## Progress

- Worktree and research brief prepared.
- WEPP-WTM detailed summary, bibliography, provenance record, and unchanged dissertation archive completed locally.
- Remaining: variant inventory, forest-lineage source audit, feature transfers, funding audit, and overall diagrams.

## Decisions

Use author-year citations and a consolidated reference section. Keep user-supplied ancestry assumptions distinct from source-confirmed adoption. Archive the supplied dissertation unchanged through Git LFS. Do not infer public software release or NSERL incorporation from publication or source access.

## Validation and limitations

Archive SHA-256 and byte equality match the supplied file; pdfinfo confirms 315 pages. Visually reviewed printed pp. 128, 265, and 266, confirming file names and the upward-flux flag contradiction. Validated 31 local links/anchors and Markdown whitespace. `python3 -m tools.wctl2 doc-lint` could not run because this interpreter lacks `typer`; no dependencies installed. Inspected all nine staged paths and confirmed the Git LFS pointer matches the archive SHA-256 and 8,653,198-byte size. Local commit prepared; no remote publication requested. The macOS worktree has an unrelated case-collision artifact (`raster_sibling_unknown_TIFFW.json`); exclude it from all commits.
