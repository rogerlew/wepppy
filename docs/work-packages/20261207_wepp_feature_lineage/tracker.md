# WEPP feature lineage tracker

Last updated: 2026-12-08 UTC. Status: complete first draft; historical audit open; security impact none.

## Progress

- Worktree and research brief prepared.
- WEPP-WTM detailed summary, bibliography, provenance record, and unchanged dissertation archive completed locally.
- Added consolidation timeline (WWEM, services/IET, ARS strategy), dated federal/USDA/ARS policy table, WEPP-Forest evidence criteria, and eleven bibliography entries.
- Completed first report draft, variant inventory, Forest-centered narrative, feature table, two diagrams, contributor/funding tables, and twenty-entry evidence ledger.
- Remaining audit: pre-2020 source recovery, first-incorporating releases, unresolved variant source packages, award-level funding, and WWEM maintenance history.

## Decisions

Use author-year citations and a consolidated reference section. Keep user-supplied ancestry assumptions distinct from source-confirmed adoption. Archive the supplied dissertation unchanged through Git LFS. Do not infer public software release or NSERL incorporation from publication or source access.

## Validation and limitations

Archive SHA-256 and byte equality match the supplied file; pdfinfo confirms 315 pages. Visually reviewed printed pp. 128, 265, and 266, confirming file names and the upward-flux flag contradiction. Validated 31 local links/anchors and Markdown whitespace. `python3 -m tools.wctl2 doc-lint` could not run because this interpreter lacks `typer`; no dependencies installed. Inspected all nine staged paths and confirmed the Git LFS pointer matches the archive SHA-256 and 8,653,198-byte size. Local commit prepared; no remote publication requested. The macOS worktree has an unrelated case-collision artifact (`raster_sibling_unknown_TIFFW.json`); exclude it from all commits.

## Consolidation and policy milestone

Completed the requested section in `docs/wepp-feature-lineage/usda-model-consolidation-and-open-science.md`. The expanded outline is durable in the research brief. Verified the April 2026 regulation supersedes the 2022 version; distinguish its code scope and federal access minimum from encouraged public sharing. No compliance judgment or unverified source-ancestry arrow is asserted. Local link/anchor and whitespace validation passed; the existing documentation-lint dependency limitation remains. Commit only the six task Markdown files; no push requested.

## Full-report draft milestone

User corrections are durable in the research brief’s Source authorities section and report introduction: use verbatim DEP imports for NSERL, local Forest source and the pinned model-change history for Forest; baseflow is not in NSERL. Complete draft and evidence ledger added; bibliography expanded and software snapshots pinned. Local Markdown links/anchors, diagram edge IDs, and whitespace checks passed. No runtime tests were run for documentation. Documentation lint remains unavailable due to missing `typer`. A portable output copy accompanies the local commit; no push requested.

## Direct source audit — December 7, 2026 Pacific

Completed five-tree feature matrix and normalized `grna.for` comparison, direct DEP patch attribution, and WQ ancestry/build-contract inspection. Cloned McGehee WQ and Lew WQ derivative under `~/src/`; reused/fetched DEP without changing its checkout. Added `source-audit.md`, reproduction script, JSON evidence, and E21–E23. Tightened oldest observed NSERL source bounds to 2010.1 (Dun routine), 2012.8 (UI activation), and 2023.017 (CO₂/channel erodibility). Added the distinct Lew chemistry derivative to the inventory/diagram. Validated deterministic artifact regeneration, local links and anchors, diagram evidence IDs, and whitespace. No runtime tests or remote publication.

## Section 5 diagram direction — December 7, 2026 Pacific

Recorded user requirement for one dated Git-style branch/merge diagram. Compared official Mermaid gitGraph documentation with Graphviz lineage/positioning/SVG capabilities; recommend Graphviz as a standalone authoring candidate, not a runtime dependency. Existing two flowcharts remain until the replacement is authored and visually checked. No packages installed.

## Unified section 5 figure — December 7, 2026 Pacific

Replaced both Mermaid diagrams with a single Graphviz branch/merge timeline. NSERL and Forest lanes are prominent; source/publication markers, incorporation arrows, uncertain links, and endpoints are explained. Retained JSON, DOT, renderer, SVG and PNG. Visually inspected final image after correcting Unicode escaping and label collisions; renderer produces no warnings. Validated evidence IDs, chronological edge ordering, local links and SVG XML; regenerated artifact hashes matched. No application dependencies or model code changed.

## Shared forest collaboration lane — December 7, 2026 Pacific

Applied user correction: rename the teal lane FSWEPP/WEPP-UI; place Hall’s numerical fixes, Dun’s forest hydrology, and Dun’s storage correction there and show separate incorporation arrows into NSERL. Treat the lane as a collaboration grouping, not one historical code repository. Retain publication/source distinctions and the 2010 retention bound for the 2008 storage annotation. Regenerate and visually inspect figure, validate links/evidence IDs, and refresh the output copy.

Validation complete: inspected the rendered PNG; all three contributions are on FSWEPP/WEPP-UI with separate arrows to NSERL. Evidence IDs, chronological ordering, SVG parsing, and whitespace checks passed. Label backgrounds keep text readable where satellite connections cross.

## Historical branch anchors — December 7, 2026 Pacific

Applied requested FSWEPP/WEPP-UI departure from WEPP 97.3 and added NSERL 2014.2 as the Forest branch anchor. E24 preserves user-supplied status for the 97.3 placement; E08 preserves the source-comparison support and unknown exact fork date for 2014.2. Removed the previous 2012.8-to-Forest baseline edge. Regenerate, visually inspect, validate, and commit the revised figure and narrative.

Validation complete: inspected the regenerated PNG; checked requested branch edges and NSERL continuity, removal of the superseded 2012.8-to-Forest edge, chronological edge order, evidence references, SVG XML, and whitespace.

## Forest lane visibility — December 7, 2026 Pacific

Renamed the lane WEPP-Forest. Enlarged the NSERL 2014.2 snapshot marker and label; emphasized its existing Forest branch with a heavier dashed stroke and an explicit ancestry label. Added optional label/size styling to the renderer. Regenerated and visually inspected PNG/SVG; SVG XML and whitespace checks passed.

## Correct Forest branch geometry — December 7, 2026 Pacific

Replaced the 2014-to-2020 diagonal with an explicit branch from NSERL 2014.2 down to a Forest baseline node in the same date column, followed by the Forest lane through 2020. Moved baseflow research markers below the source lane and moved the Boll label clear of the branch. Preserved inferred-ancestry status. Render inspected; branch endpoints, SVG XML, and whitespace validated.

Linked Srivastava’s 2013 baseflow study directly to the Forest 2014.2 baseline node as a dashed research contribution (E05/E08), preserving publication and source-baseline dates without asserting a verified code merge. Regenerated the figure and checked the connection visually.

Normalized branch line weights to the renderer’s shared evidence-style rules and gave the 2014.2 departure the same curved geometry as other branches. Retained the direct Srivastava-to-Forest baseline connection and dashed inferred ancestry.

## Simplify Forest lineage — December 7, 2026 Pacific

Per explicit user direction, placed every Forest milestone on one horizontal lane, removed the synthetic Forest 2014.2 baseline node and its edges, and connected NSERL 2014.2 directly to Srivastava baseflow. Kept the 2013 publication date explicit; this backward-date schematic connection does not assert a chronological code derivation.

## Wider schematic — December 7, 2026 Pacific

Expanded the canvas to 4500 points and increased horizontal event spacing, especially around 2014–2016. Positioned the Srivastava marker to the right of the NSERL 2014.2 anchor for a normal forward branch curve; preserved its 2013 publication date explicitly in the node label and explained the schematic placement in the figure footer and report. All Forest nodes remain on one lane.

## NSERL release-only lane — December 7, 2026 Pacific

Removed the Hall incorporation milestone from NSERL and labeled remaining visible nodes solely as releases or snapshots. Hall, Dun forest hydrology, Dun storage correction, and UI functionality now use curved transfer arrows into invisible junctions before the corresponding NSERL release/snapshot. Increased canvas width to 5400 points and spaced contributor milestones to accommodate the curves. Junction placements are schematic rather than new incorporation dates. Preserved the single Forest lane and direct 2014.2-to-Srivastava branch.

## Contributor labels — December 7, 2026 Pacific

Added selected major contributors beneath every variant/lane name, with evidence IDs. Expanded the left label column without compressing event spacing. Distinguished research collaborators from verified code authors in the caption and labeled the WEPS-WWEM names as its reporting team.

December 7, 2026 Pacific: removed the “Items not promoted to forks” subsection and both paragraphs at the user’s request. Verified section 3 follows the retained variant inventory.

## Report reconciliation — December 7, 2026 Pacific

Revised the report around the accepted ten-lane diagram without editing its dataset or rendered files. Consolidated baseflow within Forest and the chemistry derivative within WQ; aligned FSWEPP/WEPP-UI naming, NSERL contribution returns, and the inferred 2014.2 Forest branch anchor. Rewrote section 5 as a reading guide and reconciled contributor roles, including the WEPS-WWEM reporting team. Incorporated the established Savabi–Wang–McGehee succession and updated bibliography/E15 so it is no longer listed as unresolved ancestry. Exact historical packages remain an open audit item.

Validation: all ten inventory rows match diagram lane names and order; diagram evidence IDs and 64 local Markdown links/anchors pass; removed subsection remains absent; git diff confirms no figure changes; whitespace check passed. Full documentation lint remains unavailable under the previously recorded missing-typer environment limitation.

## Remote integration — December 7, 2026 Pacific

Research report and accepted figure merged through [PR #802](https://github.com/rogerlew/wepppy/pull/802), preserving source commit `bea41a3c6eff74da3328c7fb4757025f7a0ca33f` in merge commit `c2a5bdd7ea05f925cee7a722077357496e34d3e4`. All PR checks passed, including docs-quality, markdown-doc, broad-exception-guards, code-quality-observability, integration-governance and integration-governance-policy. The local missing-typer lint limitation was covered by successful CI documentation checks. The local hook check reported unsupported macOS system Python; merging used GitHub protection and did not change local master.

Fresh remote fetch and ancestry verification passed. The immutable receipt is `artifacts/integration-pr-802.json`; check evidence is `artifacts/pr-802-checks.json`. Receipt scope is ancestry, with PR validation recorded separately. This subsequent audit commit retains the receipt locally, outside its subject commit. No deployment or model runtime validation is claimed. Historical research questions remain open; the requested report integration is complete.
