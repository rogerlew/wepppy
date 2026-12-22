# WEPP feature lineage tracker

Last updated: 2026-12-22 UTC. Status: complete first draft; historical audit open; security impact none.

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

## Papanicolaou coupling extension — December 7, 2026 Pacific

Added WEPP–3ST1D (2009–2011) and WEPP–CENTURY (2014–2016), six bibliography entries, E25–E26, contributor records and 2016 study funding. Extended the figure to twelve lanes while preserving the accepted Forest layout. Public source, core edits and release adoption remain unresolved.

Validated twelve inventory lanes against the diagram, evidence IDs, preserved Forest branch/geometry, generated SVG labels/XML, and 129 local Markdown links/anchors. Render visually reviewed; Graphviz completed without warnings. Documentation lint remains unavailable because local Python lacks typer. No model runtime tests apply.

## Lab provenance correction — December 7, 2026 Pacific

Grouped the three Papanicolaou lab developments without assigning sole programming credit. Removed NSERL-to-Flow-resistance and NSERL-to-CENTURY edges; their ancestry may run through WEPP–3ST1D or directly from NSERL. Updated the report, evidence ledger and durable brief. This supersedes the earlier schematic parent placements for these two developments.

Validation: regenerated SVG/PNG, checked the absence of both assumed parent edges, lab annotation text and preserved Forest connection; SVG parsing and whitespace checks passed.

December 7, 2026 Pacific: moved the Papanicolaou lab label immediately right of the grouping bar, vertically centered at its midpoint, per user direction. Regenerated and inspected the figure; coordinate and whitespace checks passed.

## Dun/Wu and Wang feature additions — December 7, 2026 Pacific

Added the three user-approved source-feature histories, eight bibliography records, E27–E30, contributor and routing-funding records. Corrected lateral-flow incorporation to official 2006.5 and named the winter release 2008.907. Expanded early timeline spacing, with curved contribution returns and release-only NSERL nodes. ET's 2004.7 bound is thesis-reported, corroborated by later source; routing enters the official line at 2012.8. Excluded Kebebew's non-core discretization workflow and other unapproved candidates.

Validation: regenerated SVG/PNG with Graphviz 16.1.2 and visually inspected the widened diagram; corrected all return arrows to point forward. Checked 147 local links/anchors, edge evidence IDs and endpoints, twelve lanes, and unresolved Papanicolaou parentage. `git diff --check` passed. Updated output mirror. Changes remain uncommitted.

### Source-code access connections — December 7, 2026

Decision: add a dotted open-arrow source-access/adaptation relation shared by WEPP Rangeland → RHEM and SWAT → WEPP-WQ, plus the later KINEROS/DWEPP contribution. It does not assert exact source parentage. Added two variant lanes and E31–E33; reconciled inventory, reading guide and references. Discovery: public dynamic RHEM source credits Smith/Bulygina/Hernandez. Validation: Graphviz rendered SVG/PNG; visual inspection prompted extra footer space. All 156 local links/anchors, evidence IDs, forward directed edges and 14 lanes checked; git diff --check passed. Changes remain local.

December 7 layout revision complete: moved Rangeland/RHEM immediately after Forest; added the verified Laflen–Lane–Foster 1991 publication node and direct branch to the 1993 rangeland implementation. Extended early timeline and updated inventory, reading guide, E34 and references. Regenerated and visually inspected PNG/SVG; lane order, branch endpoints and evidence IDs validated; git diff --check passed.

December 7: added KINEROS (1990), KINEROS2 (FY 2000 web release), and distinct DWEPP (online 2006/print 2007) nodes. KINEROS2 → DWEPP is runoff-code reuse; WEPP → DWEPP is a separate specification-utilized edge with exact parent version unresolved. Replaced combined donor with DWEPP → dynamic RHEM. Updated report, E35–E36 and references. Graphviz PNG/SVG rendered and layout inspected; corrected chronological tick placement. Validated 161 local links/anchors, edge evidence/endpoints, forward arrows and year ordering; git diff --check passed. Uncommitted.

Moved the specification label onto the terminal WEPP → DWEPP curve just above DWEPP, and named both endpoints in the label. Detailed provenance qualification remains in E36/report. Regenerated figure; whitespace check passed.

December 7 typography/layout revision: enlarged all figure text by 40%, with scaled label offsets and footer spacing. Moved WEPP-WQ immediately below WEPP-Forest; moved WEPP-HE / VIC, OMS-WWEM and WEPS-based WWEM above NSERL WEPP, as requested. Repositioned related donor/edge labels and expanded vertical canvas. Regenerated and visually inspected SVG/PNG; checked lane ordering and git diff --check. Refreshed output mirror.

December 7 follow-up: placed Daily Erosion directly above WEPP-WTM, directly above NSERL WEPP. Increased all fonts a further 25% (1.75 times original), expanded vertical spacing and adjusted crowded label offsets. Regenerated figure, visually reviewed layout, verified requested order and refreshed output mirror.

December 7 layout refinement: moved WEPS-based WWEM to the first lane, above WEPP-HE / VIC. Moved the Flow resistance / WEPP–CENTURY provenance note beneath the Papanicolaou lab heading, centered as a wrapped five-line block to the right of the grouping bar. Retained provenance qualifications and evidence IDs. Regenerated and visually inspected the figure; lane order/alignment assertions and git diff --check passed. Refreshed output mirror.

December 7: swapped WEPP-WTM and Daily Erosion lanes at user request; order is now WEPP-WTM, Daily Erosion, NSERL WEPP. Regenerated and visually inspected SVG/PNG; git diff --check passed. Refreshed output mirror.

December 7 integration preparation: reconciled the report inventory with the final fifteen-lane figure and recorded the final layout in the research brief. Validated edge endpoints, evidence IDs, 160 local file links, rendered artifacts and git diff --check. Local doc-lint remains unavailable because typer is missing; the protected PR documentation checks will supply lint evidence. Hook check reports macOS system Python below 3.10; use GitHub protected merge without changing local master. Exclude the unrelated raster case-collision artifact.

December 7 integration complete: PR #803 (https://github.com/rogerlew/wepppy/pull/803) merged as 6743eb2d1138f3edb847a6ebc41dc3b22a0255b4, preserving accepted head 4b375ab98b6f9f3162f1fe8a416448614b5a879e and research commit 2ada50963c592041b58f5d957772d962743e99fe. All seven PR checks passed, including docs-quality, markdown-doc and both integration-governance checks. Fresh fetch/ancestry verification passed at 2026-12-08T03:53:09Z. Receipts: artifacts/integration-pr-803.json and artifacts/pr-803-checks.json. This subsequent local audit commit records the merge outside its subject commit; no deployment is claimed.

December 7 lineage correction: E05/E06 belong on FSWEPP/WEPP-UI. WEPP-Forest begins at the integration of NSERL 2014.2 changes into Anurag’s existing baseflow / WEPP-UI implementation, then continues to the May 2020 repository import supporting WEPPcloud. Integrator and repository-purpose attribution are user-supplied; specific inherited source changes are directly verified. The junction has no date or “date unknown” label. This supersedes the earlier 2014.2-to-E05 branch and the proposed 2012.8-to-E05 branch.

Validation: regenerated and visually inspected Graphviz SVG/PNG; shifted the Boll label clear of the NSERL merge curve. Checked integration endpoints, E05/E06 lane placement, local file links and git diff --check. Refreshed output mirror; changes remain uncommitted.

December 7: PR #804 (https://github.com/rogerlew/wepppy/pull/804) merged as d0b0799a2e74f3e9019911348c63fd86ff3e145c, preserving accepted head 2aa1a8ca572f6f3e52ffb8c4f903d697791591b6 and research commit d8a08e3a1. All five reported PR checks passed. Fresh remote ancestry verification passed at 2026-12-08T04:16:05Z; retained artifacts/integration-pr-804.json and artifacts/pr-804-checks.json in this subsequent local audit commit. No deployment claimed.

December 7 contributor correction: distinguished Jan Boll’s University of Idaho period from his move to WSU in 2015, verified against WSU’s institutional biography. Recorded Boll → Brooks and Wu → Srivastava/Dobre major-professor relationships; distinguished user-supplied advising attributions from the independently documented Srivastava dissertation chair. Updated contributor rows and references. Figure unchanged. Checked whitespace and refreshed output mirror.

December 7 advising-network addition: added the graduate advising and research mentorship subsection to report section 6, with six verified committee relationships spanning Dun, Wang, Srivastava, Wagenbrenner, Deval and Christensen. Added institutional references and Dun’s mentorship/data-support acknowledgments; upgraded Wu–Dobre supervision from user-supplied to independently supported by the WSU alumni account. Dobre’s Forest Service committee membership remains unverified. Figure unchanged because these are academic relationships, not software ancestry. Validated local reference anchors and git diff --check; refreshed output mirror. Uncommitted.

December 7: added user-supplied Jan Boll and Erin Brooks committee roles for Kebebew to the section 6 advising table and references. Left degree details and chair unassigned pending institutional verification; retained the distinction that Kebebew did not make source-code changes. Checked table continuity, reference anchor and whitespace; refreshed output mirror. Uncommitted.

December 7, 2026 Pacific: added Ohio State Elliot–Wu collaboration and WSU Wu–Papanicolaou overlap to report section 6 with seven reference entries. Elliot’s formal advising role and Papanicolaou’s exact WSU start date remain unverified. Figure unchanged; references and whitespace checked; output mirror refreshed.

December 7, 2026 Pacific: added Robichaud’s 1996 Idaho agricultural-engineering PhD and major professor Myron P. Molnau, citing the university catalog and commencement record. Recorded Lew’s proposed Elliot/Robichaud funding of Wu’s graduate students as an explicitly unverified funding-research hypothesis. Checked reference anchors and whitespace; refreshed output mirror.

December 7 integration preparation: reviewed contributor/advising references and funding-hypothesis scope; local links/anchors and git diff --check passed. wctl is not on PATH. Local hook installer check reports unsupported /usr/bin/python3 (<3.10); no hook or shared-master ref changed. Integration will use GitHub PR merge and required remote governance checks.

## RILL1D · December 22, 2026 Pacific

Added E37 and a sixteenth lane to the [report](../../wepp-feature-lineage/report.md#papanicolaou-lab-related-research-developments). The two inputs are hydraulic design and erosion equations. Direct source reuse and release incorporation remain open. Checked 104 bibliography links from the report and ledger, inspected the figure and reproduced the DOT, SVG and PNG byte for byte with neato 2.43.0.
