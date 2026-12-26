# WEPP feature and fork lineage

Status: complete report draft; direct source-audit update December 7, 2026 Pacific. Detailed historical audit remains open.

[Full report](report.md) | [Direct source audit](source-audit.md) | [Evidence ledger](evidence-ledger.md) | [USDA consolidation and open science](usda-model-consolidation-and-open-science.md) | [WEPP-WTM detailed summary](variants/wepp-wtm.md) | [References](references.md) | [Dissertation archive](references/README.md)

Active plan: `docs/work-packages/20261207_wepp_feature_lineage/prompts/active/lineage_execplan.md`.

## Purpose

Document the lineage of WEPP features and source-code variants, with WEPP-Forest
as the central focus. Track people, institutions, dates, funding, and the movement
of features between research implementations and maintained model branches.

## Required deliverables

- A consolidated References section with full bibliographic entries and stable
  citation keys. Use author-year citations throughout the narrative and tables,
  linked to the corresponding reference entry. Include DOI or source URL and
  page/section locators where they support specific claims. Cite software using
  repository, version/commit, and access date. Diagram edges must reference
  evidence-ledger entries that carry citations. Clearly label user-supplied
  assumptions and unresolved claims rather than presenting them as published
  evidence.
- A sourced narrative of WEPP-Forest development and its relationship to NSERL.
- A feature ledger with origin, implementation, adoption, and release evidence.
- A fork inventory distinguishing source derivatives from interfaces and input
  parameterizations.
- People and institution records with roles and time-specific affiliations.
- Funding records with sponsor, award/project identifier, supported work,
  dates, and the exact acknowledgment or award source. Unknown funding remains
  explicitly unknown; affiliation does not establish sponsorship.
- One dated branch-and-merge timeline in section 5, styled like a Git history,
  showing forks and feature transfers into NSERL and WEPP-Forest. This supersedes
  the draft’s two separate Mermaid flowcharts. Every adoption arrow must identify
  its destination branch; avoid the ambiguous phrase "main branch". Distinguish
  whole-lineage forks/merges from individual feature transfers and uncertain links.

- Dated USDA model-consolidation initiatives and objectives, plus federal, USDA,
  and ARS software-sharing, transparency, and reproducibility policies. Distinguish
  requirements from strategies and public release from federal reuse.

## Evidence model

Each feature record should contain: stable ID, description, origin model/version,
people and documented roles, institutions, implementation date or interval,
publication date, funding references, source availability, destination
model/branch/version, adoption date or interval, source files/commits, citations
with page/line locators, confidence, and unresolved questions.

Distinguish publication authorship, implementation credit, advising, maintenance,
and funding. Publication dates are not automatically implementation dates.
Ancestry or matching code establishes stronger adoption evidence than coauthorship.
Distinguish historical incorporation from retention in a current release.

Use explicit statuses: source-confirmed, publication-reported, user-supplied,
inferred, and unresolved. Diagram edges must distinguish feature incorporation,
fork ancestry, and conceptual influence; inferred edges should be dashed.

## Source authorities

Use Daily Erosion’s verbatim NSERL source imports as the NSERL reference, separating DEP-local patches. Use `~/src/wepp-forest` and its `docs/nserl-model-change-history.md` for Forest source/history. The user confirms that groundwater/baseflow is not in NSERL WEPP; record it as a Forest-lineage addition.

## User-provided working assumptions and corrections

- Center the forest lineage on WEPP-UI -> WEPP groundwater/baseflow ->
  WEPP-Forest. This is a user-supplied lineage pending dated source references.
- Treat Flanagan-associated papers as NSERL-associated for initial organization.
  This grouping does not by itself prove that every feature entered a released
  NSERL executable; verify adoption separately.
- Disturbed WEPP denotes the Moscow Rocky Mountain Research Station online
  interface; do not count the interface alone as a source-code fork.
- Do not credit Mary Ellen Miller or Moore with source edits solely from
  publication authorship, model application, or calibration.
- Check Shuhui Dun's role in forest and infiltration changes; distinguish it
  from Elliot's collaboration and publication roles.
- Keep David Hall (DEH) distinct from other contributors who may use the same
  initials, including in Daily Erosion Project code.

## Starting sources and leads

### Variant inventory corrections (user-supplied)

- Include WEPP-HE / VIC–WEPP as a candidate coupled-model variant. Verify whether
  the two names denote one implementation or related implementations, and whether
  WEPP routines were modified, extracted, or coupled through an external driver.
- Place WEPP-CO2 and WEPP_CE in the NSERL main-branch feature history for initial
  organization, rather than counting it as a separate fork. The user believes
  these changes are incorporated upstream; the literature establishes that CE means channel erosion and is distinct from CO2.
  Confirm the first incorporating source version/release for each.
- A coupled model can qualify as a distinct computational implementation even
  when its extracted WEPP erosion routines retain their original equations.
  Record coupling architecture separately from modifications to WEPP routines.

- Local WEPP-Forest checkout: `/Users/roger/src/wepp-forest`.
- [WEPP-Forest contributor record](https://github.com/wepp-in-the-woods/wepp-forest/commit/2257e5aab).
- [Daily Erosion Project source](https://github.com/dailyerosion/dep/tree/main/src).
- [Water Resources Research paper, DOI 10.1002/2017WR021109](https://doi.org/10.1002/2017WR021109).
- [Moore dissertation](https://repository.lib.ncsu.edu/server/api/core/bitstreams/64ee48c5-b260-41b8-9ea5-d90b61adecb8/content).
- Local dissertations: `/Users/roger/Downloads/moore-wepp-dissertation.pdf` and
  `/Users/roger/Downloads/wepp-wtm-file_0ca39514.pdf`.
- [Oztekin WEPP-WTM follow-up paper](https://elibrary.asabe.org/abstract.asp?aid=16450).
- [WWEM 2011 development presentation](https://topsoil.nserl.purdue.edu/~flanagan/isele2011/presentations/11064-Ascough.pdf).
- [WWEM 2011 paper](https://elibrary.asabe.org/abstract.asp?aid=39260).
- [NSERL 2012 development report](https://library.wur.nl/ojs/index.php/AE2012/article/view/13159/12688).

WEPP-WTM and the two WWEM prototype paths are research leads, not established
ancestors of WEPP-Forest. Recheck previous conversational findings against these
sources before promoting them into the feature ledger.

## Next research steps

1. Maintain the active work package and ExecPlan for the sustained investigation.
2. Inventory existing WEPP-Forest history, contributor records, release notes,
   publications, and acknowledgments in the fetched repository.
3. Establish dated forest-lineage milestones and audit the source evidence for
   transfers between NSERL and forest variants.
4. Populate the feature, people/institution, funding, and fork records with
   independently traceable citations.
5. Build the diagram from the evidence ledger and review every adoption edge.

This report changes documentation only. It makes no claim that the historical
research, funding audit, or lineage diagram is complete.

## Accepted document outline

1. Scope and terminology.
2. WEPP variant inventory.
3. WEPP-Forest lineage.
4. Feature origins and incorporation.
5. Lineage and feature-transfer diagrams.
6. People, institutions, and funding.
7. USDA model consolidation and open-science policy context.
8. Unresolved questions.
9. References.

Appendix: claim-level evidence ledger with source locators and confidence.

## Timeline rendering direction — December 7, 2026 Pacific

User requested a single Git-style branch/merge timeline for section 5 and a software-package recommendation. Graphviz is the preferred candidate for the final static figure: explicit year columns or fixed positions, named branch lanes, different edge styles for adoption versus uncertain ancestry, and SVG export. Mermaid `gitGraph` is a lower-effort option already compatible with the draft’s text-diagram approach, but its documented ordering is command-based, not a proportional calendar axis. Implemented in section 5 as one Graphviz SVG/PNG timeline with versioned JSON and DOT sources; rendered output visually inspected. Graphviz was installed with user authorization as a documentation tool; no runtime integration.

Primary tool references: [Mermaid GitGraph](https://mermaid.js.org/syntax/gitgraph.html), [Graphviz historical UNIX lineage example](https://graphviz.org/Gallery/directed/unix.html), [Graphviz node positioning](https://graphviz.org/docs/attrs/pos/), [Graphviz SVG export](https://graphviz.org/docs/outputs/svg/). Graphviz 16.1.2 is installed and verified. Its use is isolated to documentation rendering; the application dependency manifests are unchanged.

### Shared forest collaboration lane

User correction, December 7, 2026 Pacific: label the timeline lane **FSWEPP/WEPP-UI**, reflecting shared collaborators. Place Hall’s numerical fixes, Dun’s forest hydrology, and Dun’s storage correction on that lane with separate incorporation arrows to NSERL. Preserve the distinction between a collaboration grouping and a single executable/repository; FSWEPP interfaces alone remain excluded from the source-variant inventory.

### Historical branch anchors

User correction, December 7, 2026 Pacific: branch FSWEPP/WEPP-UI from WEPP 97.3; add the NSERL WEPP 2014.2 snapshot and branch toward WEPP-Forest from it. The 97.3 placement is user-supplied pending independent archival verification. The 2014.2 relationship is supported by the Forest model-change history’s normalized source comparison; exact fork date remains unknown. Both relationships are drawn explicitly, with dashed ancestry connections preserving the evidence distinction.

### Report and accepted diagram consistency

December 7, 2026 Pacific: the user accepted the diagram and requested reconciliation of the report to it. Preserve the figure while matching the ten-lane inventory, FSWEPP/WEPP-UI collaboration grouping, NSERL release/snapshot-only nodes and contribution returns, the 2014.2-to-baseflow Forest ancestry, one Forest lane, and the WQ derivative/host relationship. Preserve evidence distinctions between scientific publication, source baseline, integration and release dates.

## Papanicolaou coupling additions

At the user's request, add WEPP–3ST1D and WEPP–CENTURY to the report, references and figure. Track them as publication-reported coupled variants, with core-source edits, parent versions and upstream incorporation unresolved. Keep the accepted Forest geometry. Include contributor labels, dated publication milestones and E25–E26 evidence records. Do not infer that the 2018 resistance model is the source ancestor of either coupling.

## Lab grouping and unresolved branching

User correction: Papanicolaou represents a lab and collaborators, not an individual code branch. Group Flow resistance, WEPP–3ST1D and WEPP–CENTURY visually and narratively. The branching provenance of Flow resistance and WEPP–CENTURY is unknown: they could derive through WEPP–3ST1D or directly from NSERL. Remove their assumed NSERL parent edges rather than drawing competing speculative branches. This supersedes their earlier schematic parent placements.

## Additional shared feature histories

User approved Dun/Wu Penman–Monteith ET, winter hydrology, and Li Wang channel routing as additions. Represent them within FSWEPP/WEPP-UI, with source/release-qualified returns to NSERL. Add 2006.5 and correct the first documented lateral-flow incorporation; preserve 2008.907 as the winter release. Kebebew's OFE discretization work is not a source-code modification and is excluded from the source-feature lineage. Do not add other search candidates without further direction.

Approved December 7, 2026: include WEPP Rangeland and RHEM; distinguish source-code access/adaptation from ancestry/incorporation. Use the same dotted open-arrow symbol for WEPP Rangeland → RHEM and SWAT → WEPP-WQ. Preserve exact RHEM parent uncertainty and show later KINEROS/DWEPP contribution.

Layout revision: order WEPP-Forest, WEPP Rangeland, RHEM, WEPP-WQ. Add first WEPP node for Laflen–Lane–Foster (1991), explicitly a publication, and branch Rangeland from it. Preserve source-access edge semantics.

Approved: separate KINEROS 1990, KINEROS2 FY 2000 web release and DWEPP 2006/2007 nodes. Explicit KINEROS2 → DWEPP runoff-code reuse and WEPP → DWEPP specification-utilized link; exact WEPP release unresolved.

Final accepted layout (December 7): WEPS-based WWEM, WEPP-HE / VIC, OMS-WWEM, WEPP-WTM, Daily Erosion, NSERL WEPP, FSWEPP/WEPP-UI, WEPP-Forest, WEPP-WQ, WEPP Rangeland, RHEM, KINEROS / DWEPP, Flow resistance, WEPP–3ST1D, WEPP–CENTURY. This supersedes earlier row-order notes. All text uses 1.75 times the original font sizes; the wrapped provenance note sits beneath the Papanicolaou lab label.

December 7 lineage correction: E05/E06 belong on FSWEPP/WEPP-UI. WEPP-Forest begins at the integration of NSERL 2014.2 changes into Anurag’s existing baseflow / WEPP-UI implementation, then continues to the May 2020 repository import supporting WEPPcloud. Integrator and repository-purpose attribution are user-supplied; specific inherited source changes are directly verified. The junction has no date or “date unknown” label. This supersedes the earlier 2014.2-to-E05 branch and the proposed 2012.8-to-E05 branch.

## RILL1D addition — December 22, 2026 Pacific

Append the RILL1D publication to the Papanicolaou lab group. E37 links its hydraulic design to 3ST1D and its rill erosion equations to WEPP. Keep both links at the specification level pending source evidence.

Did the lab send any of these implementations to NSERL? Look for dated transfer records identifying the model, files and recipients. Compare any recovered files with the release sources to establish whether NSERL incorporated them.
