# WEPP feature lineage research plan

## Purpose and context

Readers need a cited history of WEPP source variants and feature transfers, centered on the user-supplied WEPP-UI -> groundwater/baseflow -> WEPP-Forest lineage. A variant is a distinct computational implementation, including coupled models; an interface alone is not a variant. The worktree is `/Users/roger/src/wepppy-worktrees/wepp-feature-lineage`, branch `docs/wepp-feature-lineage`. Durable scope and sources are in `docs/wepp-feature-lineage/research-brief.md`.

## Progress

- [x] (2026-12-22 Pacific) Added RILL1D to the inventory, lab grouping, bibliography, ledger and rendered timeline.

- [x] (December 7, 2026 Pacific) Added cited Elliot–Wu Ohio State collaboration and Wu–Papanicolaou WSU overlap to report section 6.

- [x] (December 7, 2026 Pacific) Added Papanicolaou collaboration coupling histories, six references, E25–E26, contributor/funding records and two diagram lanes.

- [x] (2026-12-08 00:56 UTC) Prepared research brief and fetched-master worktree.
- [x] (2026-12-08 00:56 UTC) Read dissertation methods, acknowledgments, evaluation, and input specifications.
- [x] (2026-12-08 UTC) Archived unchanged dissertation; authored detailed summary, funding record, bibliography, and provenance.
- [x] (2026-12-08 UTC) Validated PDF byte identity, 315-page readback, critical-page rendering, and 31 local links/anchors.
- [x] (2026-12-08 UTC) Prepared local commit after inspecting all nine staged paths and the matching LFS SHA-256 pointer.
- [x] (2026-12-08 UTC) Added cited consolidation history and dated USDA/ARS open-science policy context.
- [x] (2026-12-08 UTC) Completed all nine sections of the first full report draft, two Mermaid diagrams, twenty evidence records, and expanded bibliography.
- [x] (December 7, 2026 Pacific) Completed reproducible five-tree source matrix, DEP patch audit, and WQ ancestry/build-pin audit.
- [x] (December 7, 2026 Pacific) Replaced section 5 with one Graphviz timeline; retained JSON/DOT/generator and visually checked SVG/PNG output.
- [ ] Complete exhaustive historical source/first-release/funding audit for the explicitly unresolved records.

## Plan of work and milestones

The current added milestone documents USDA consolidation objectives and software/public-access/scientific-integrity policy in `docs/wepp-feature-lineage/usda-model-consolidation-and-open-science.md`, with full entries in `references.md`. Use original dated regulations, statutes, and agency research reports. Distinguish model integration from shared interfaces, public release from federal reuse, and requirements from aspirations. Resolve the newly found April 7, 2026 revision of DR 1020-006 against older NAL guidance; do not apply current rules retroactively to historical forks. Validate citations and internal links, update this plan and tracker, and commit this bounded documentation addition locally.

The first milestone archives `/Users/roger/Downloads/wepp-wtm-file_0ca39514.pdf` as `docs/wepp-feature-lineage/references/oztekin-2000-wepp-wtm-dissertation.pdf`. Write provenance and checksum metadata, a consolidated `references.md`, and `variants/wepp-wtm.md`. Cover source files, hourly water balance, runoff, drainage/subirrigation, water table, capillary rise, root/ET choices, input changes, evaluation, limitations, people, institutions, financial supporters, and availability. Use the dissertation's printed page numbers with PDF page anchors; printed Arabic page n is PDF page n+25. Source code has not been recovered, so describe changes as dissertation-reported.

The next milestone builds a provisional inventory before filling in all variants. Use the expanded nine-part outline in the package. Audit source and publications for each forest-lineage stage and feature transfer, then add people and funding records and cited Mermaid diagrams. Solid incorporation arrows require evidence; user assumptions and conceptual influence must be identified separately. Do not treat a Flanagan coauthorship as proof of inclusion in a particular released binary.

## Concrete steps and validation

Work only in this task worktree. Copy the PDF without modifying it; compare SHA-256 with the supplied file and run `pdfinfo`. Use `pdftotext` for reading and `pdftoppm` for critical scanned pages. Compare citations against complete sections, including evaluation limitations. Run `wctl doc-lint --path docs/wepp-feature-lineage` if available and record unavailability honestly. Check local Markdown links, whitespace, and the staged file list. Inspect the staged PDF for a Git LFS pointer with the original SHA-256, then create a local documentation commit. No push is requested for this milestone.

Acceptance for this milestone is a reader-accessible detailed summary, full reference entry, unchanged 315-page dissertation archive, and commit containing only research files and tracking updates. No model execution tests are required because no model code changes.

## Surprises & Discoveries

The 2017 observatory inventory groups WEPP-Rill1D(3ST1D) together. The 2010 paper separates hydraulic design from sediment equations, and Tennessee project 2019TN248B cites the work for gully incision.

WEPP–3ST1D has a 2009 proposal and 2011 preliminary application; WEPP–CENTURY has explicit off-the-shelf/loose-coupling descriptions. These support additional coupled variants without proving separate WEPP-core forks.

Direct audit found identical normalized `grna.for` content across DEP’s 2010.1, 2012.8, 2023, and 2024 imports. UI activation is already present in the release-labeled 2012.8 import; CO₂ and daily channel erodibility in verbatim 2023.017. The 2024 directory name differs from its internal 2024.204 banner. Forest consumes a separately modified Lew WQ source pin descended from McGehee HEAD, then applies three host patches.

The April 7, 2026 DR 1020-006 supersedes the 2022 text still described by some NAL guidance. Its code provisions distinguish federal access from encouraged public sharing, with deployment and date conditions. The original contains inconsistent internal cross-references; cite actual subsections/pages.

The filesystem has a pre-existing case-collision artifact unrelated to this task; never stage it. Appendix L uses inconsistent switch conventions and appears to contradict itself for upward-flux input. The root-depth prose may also require source clarification. Preserve these uncertainties rather than invent executable semantics.

## Decision Log

December 22, 2026 Pacific. Represent both RILL1D inputs as specification links under E37. A public source package or documented file transfer would be needed to establish code ancestry.

December 7, 2026 Pacific: extend the accepted diagram to twelve lanes, preserving Forest geometry. Use schematic dashed WEPP-family departures for the two new couplings and label unknown parent versions; no upstream-return or flow-resistance ancestry claim.

On 2026-12-08 UTC, incorporated user corrections: NSERL source authority is DEP’s verbatim imports; groundwater/baseflow is absent from NSERL; local Forest source and `docs/nserl-model-change-history.md` are the Forest references. The report names both authorities prominently. Publication research and source integration have separate milestones because the 2016 Tahoe study explicitly used post-processing. WEPP_CE denotes channel erosion and is distinct from CO₂.

On 2026-12-08 UTC, added the requested policy context using dated original authorities. Separate WWEM integration, IET/service delivery, and strategic objectives; none alone proves source ancestry. Distinguish the historical OMB pilot from current federal sharing requirements and avoid retrospective compliance judgments.

On 2026-12-08 UTC, archive the user-provided dissertation unchanged with its existing notices and bibliographic provenance. Record funding only at the scope supported by its acknowledgment. Separate original-model evaluation, WEPP-WTM evaluation, and DRAINMOD modifications. This avoids transferring results or credit between distinct implementations.

## Outcomes & Retrospective

The December 22 update adds a sixteenth lane. All 104 report and ledger links into the bibliography resolve. Repeated rendering produced identical DOT, SVG and PNG files. Whether the lab transferred code to NSERL remains an open question.

Papanicolaou coupling extension: Validated twelve inventory lanes against the diagram, evidence IDs, preserved Forest branch/geometry, generated SVG labels/XML, and 129 local Markdown links/anchors. Render visually reviewed; Graphviz completed without warnings. Documentation lint remains unavailable because local Python lacks typer. No model runtime tests apply.

Source-audit continuation completed December 7, 2026 Pacific: cloned the two WQ repositories under `~/src`, fetched existing DEP, and inspected pinned committed sources. Added reproducible script and retained JSON, source-audit chapter, and E21–E23 records; updated report bounds and WQ fork diagram. No existing working trees changed. Link/anchor, deterministic artifact, diagram ID, and whitespace checks passed. Historical first-release/funding gaps remain explicitly open.

The complete report draft is now in `report.md`, with twenty diagram/claim records in `evidence-ledger.md`. All agreed sections are populated; unknown funding and source transitions are explicitly retained. Checked Forest import/history and NSERL UI, infiltration, CO₂, and channel-erodibility source locators. This milestone completes drafting, not the exhaustive evidence audit. Local links/anchors, diagram edge IDs, and whitespace validated; no runtime tests apply. A portable copy is placed in the session outputs directory.

The consolidation/policy section and eleven new reference entries are complete; local links and whitespace were checked. Immediate archival and summary deliverables are complete locally. The source archive matches SHA-256 `ff8ed70f3f5f7a104439c18444b62d13725df69530a0f82de515a65f5c04ffc9`. Link/anchor and whitespace checks passed. Documentation lint could not run because the host interpreter lacks `typer`. Full lineage research is not complete.

## Idempotence, recovery, and dependencies

Use existing Python, Poppler, Git, and Git LFS. Recopy only the task archive if checksum verification fails. Do not reset other files or worktrees. Stage explicit paths rather than the entire checkout. No new services or dependencies are required.

Revision: 2026-12-08 UTC, initial plan for the accepted lineage scope and immediate WEPP-WTM archival milestone.

Revision: 2026-12-08 UTC, expanded scope and completed consolidation/policy milestone at user request; broader lineage investigation remains open.

## Full-report draft milestone

User requested the rest of the report on 2026-12-08 UTC. Produce `report.md` with all nine accepted sections and `evidence-ledger.md` linking every diagram edge to dated publications or pinned source. Extend the existing bibliography. Inspect Forest Git history and the public DEP baseline to distinguish inherited code, later features, and NSERL incorporation. Keep incomplete funding and exact first-release dates explicit rather than omitting sections. A complete draft is the acceptance target; an exhaustive historical audit remains a separate research task. Validate local links, citation anchors, diagram IDs, and whitespace; commit task files locally and place a readable copy under the session outputs directory.

## Source-audit continuation — December 7, 2026 Pacific

User authorized clones in `~/src/` and asked to proceed. Reuse and fetch the existing DEP checkout without switching its working branch; clone upstream McGehee WQ and Roger Lew's WQ derivative separately. Inspect committed source, not working edits. Deliver a reproducible snapshot-marker matrix and a source-audit chapter covering oldest observed feature presence, DEP-local patch identities, and the exact WQ ancestry/build contract. Update report/ledger/references with stronger evidence while preserving the distinction between oldest inspected release and first release. Commit documentation and audit script/artifact only; do not rebuild model code or publish repositories.

## Timeline design correction — December 7, 2026 Pacific

User now wants one chronological Git-style branch/merge diagram in section 5, replacing the two draft flowcharts. Tool research favors Graphviz for an exportable dated figure with independent uncertainty/feature-transfer edge styling; Mermaid gitGraph is the simpler alternative. Requirement and official references are durable in the research brief. No renderer installed and no replacement figure claimed complete. Next diagram milestone: create a dated event/edge dataset from the ledger, generate one figure, visually verify labels/paths/date alignment, then replace section 5. Avoid fabricating merge dates or a baseflow-to-NSERL transfer.

## Unified timeline implementation — December 7, 2026 Pacific

Graphviz 16.1.2 is installed with user authorization. Replace section 5 with one SVG/PNG figure generated from a versioned event/edge dataset. Use ordered year columns (explicitly not a proportional elapsed-time scale), Git-style branch lanes, strong NSERL/Forest emphasis, and source/publication/uncertainty styling. Keep evidence IDs on milestones and in edge metadata. Date research milestones separately from integrated source; do not invent fork dates or imply that an endpoint means abandonment. Render and visually inspect the actual artifact before delivery, validate evidence links and generator reproducibility, then commit the figure, sources, and tracking updates.

Unified-timeline outcome: section 5 now contains one figure plus a reading guide. Retained JSON event/edge evidence, generated DOT, SVG, PNG, and generator. Corrected Unicode escaping and label/connector overlaps after visual inspection. Graphviz rendering completes without warnings. Evidence IDs, chronological edge ordering, local links, SVG parsing, and deterministic regeneration checked. No runtime model changes.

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

Revision: December 7, 2026 Pacific, user-requested Papanicolaou report/reference/figure extension. Local documentation update; historical source recovery remains open.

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

December 7 institutional-network addition: documented the 1991–1993 Elliot affiliation transition, 1993 Elliot–Wu coauthorship, Wu’s 1994 PhD, and 1998–2003 WSU overlap with Papanicolaou. Decision: describe verified collaboration and institutional overlap without asserting an unverified dissertation advisor or code transfer. Added seven reference entries; figure unchanged. Checked citation anchors and whitespace, and refreshed the output mirror.

December 7, 2026 Pacific: added Robichaud’s 1996 Idaho agricultural-engineering PhD and major professor Myron P. Molnau, citing the university catalog and commencement record. Recorded Lew’s proposed Elliot/Robichaud funding of Wu’s graduate students as an explicitly unverified funding-research hypothesis. Checked reference anchors and whitespace; refreshed output mirror.

December 7 integration preparation: reviewed contributor/advising references and funding-hypothesis scope; local links/anchors and git diff --check passed. wctl is not on PATH. Local hook installer check reports unsupported /usr/bin/python3 (<3.10); no hook or shared-master ref changed. Integration will use GitHub PR merge and required remote governance checks.
