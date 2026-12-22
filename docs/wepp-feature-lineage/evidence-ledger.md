# Claim and diagram evidence ledger

Draft audit updated December 22, 2026 Pacific. IDs are stable references for the [report](report.md). A source-presence claim is bounded to the pinned tree. “Repository-reported” means a maintainer comparison or release record was inspected but its full experiment was not rerun. No model binaries were executed for this documentation task.

**Source authority:** use Daily Erosion's verbatim NSERL imports for NSERL source claims and `/Users/roger/src/wepp-forest` at the pinned commits for Forest claims. DEP-local patches are a separate derivative. The user explicitly confirms that groundwater/baseflow is absent from NSERL WEPP; the inspected NSERL entry point also lacks the Forest groundwater coefficient interface.

| ID | Claim or diagram edge | Evidence and locator | Status / limit |
| --- | --- | --- | --- |
| E01 | Hall contributions retained in NSERL and Forest | [DEP NSERL `contin.for`](https://github.com/dailyerosion/dep/blob/5e746b578e8999044727fc6a4a50302ccf605bae/src/wepp20240930/contin.for#L923), `grow.for`, `watdst.for`; [Forest contributor record](https://github.com/wepp-in-the-woods/wepp-forest/blob/2257e5aab/CONTRIBUTORS.md#david-hall-attribution-detail). Explicit March 6–7, 2000 annotations; local Forest `contin.for` inspected. | Source attribution and documented cross-tree corroboration. Active safeguards differ from commented alternatives. No independent Hall fork established. |
| E02 | Forest subsurface hydrology evaluated as WEPP v2008.9 | [Dun et al. 2009](references.md#dun-et-al-2009), abstract p. 46 and conclusions p. 53. | Publication-reported evaluated version, not first incorporation: official 2006.5 incorporation is recorded in E30. This is lateral-flow/percolation work, not groundwater/baseflow. |
| E03 | WEPP-UI is a hydrologic research variant | [Boll et al. 2015](references.md#boll-et-al-2015). | Publication-supported research identity; exact pre-publication source package/date unresolved. |
| E04 | UI activation path present in NSERL and Forest | [NSERL `main.for`](https://github.com/dailyerosion/dep/blob/5e746b578e8999044727fc6a4a50302ccf605bae/src/wepp20240930/main.for#L116); Forest May 2020 `main.for`, line 161. | Source-confirmed reader presence. Does not establish every algorithm matches the paper or that later Forest modifications were merged upstream. |
| E05 | Groundwater reservoir research by 2013 | [Srivastava et al. 2013](references.md#srivastava-et-al-2013), pp. 603–609. | FSWEPP/WEPP-UI research milestone. Also dissertation Chapter 2: auxiliary Excel baseflow calculation; distinguish later Chapter 3 v2012.8 implementation. [Dissertation](references.md#srivastava-dissertation-2013). |
| E06 | Tahoe baseflow remained post-processing in the 2016 study | [Brooks et al. 2016](references.md#brooks-et-al-2016), pp. 400–401. | Direct published description and recommendation for future integration. Placed on FSWEPP/WEPP-UI; dashed links denote research continuity, not exact Git ancestry. |
| E07 | Integrated baseflow and phosphorus in first Forest source import | [`48c4be0d5` import](https://github.com/wepp-in-the-woods/wepp-forest/tree/48c4be0d57cc895ef43e3cc920ae623e54839455/WEPP_Lake_Tahoe_5_15_2020): `main.for` lines 121–161, `contin.for` lines 1082–1115; locally inspected with `git show`. | Source-confirmed by May 15, 2020. A. Srivastava explicitly credited in code. Exact earlier implementation date unknown. |
| E08 | NSERL 2014.2 changes combined with the baseflow / WEPP-UI implementation that became WEPP-Forest | [Historical source archive](references.md#nserl-historical-source-archive); first Forest import `48c4be0d5`; user account, December 7, 2026. | Direct file comparison confirms inheritance of 2014.2 changes. User attributes their integration to Anurag and repository creation to WEPPcloud support. The diagram represents the two inputs converging into Forest, without assigning the integration a date. Circa 2016 remains a hypothesis. |
| E09 | First import develops into maintained Forest source | [Pinned Git tree/history](https://github.com/wepp-in-the-woods/wepp-forest/tree/2257e5aab); [2020 integration](https://github.com/wepp-in-the-woods/wepp-forest/commit/ebb27eb1a); [seepage revision](https://github.com/wepp-in-the-woods/wepp-forest/commit/f3459708f); [comparison](https://github.com/wepp-in-the-woods/wepp-forest/blob/2257e5aab/docs/nserl-model-change-history.md). | Git history independently inspected; detailed release validation summarized from repository records, not rerun. |
| E10 | DEP is an NSERL derivative with local changes | [DEP source 2026](references.md#dep-source-2026), verbatim-import commits and pinned `src/README.md`. | Source-distribution and maintainer-described changes: output, SLR, capacities, compiler configuration, frozen-soil workaround. The 2024 local delta is now audited in E22. |
| E11 | WEPP 97.3 → WEPP-WTM | [Oztekin 2000](references.md#oztekin-2000), implementation chapter p. 128 and appendices; [detailed summary](variants/wepp-wtm.md). | Dissertation-reported source changes, not recovered modified source. No NSERL or Forest adoption arrow warranted. |
| E12 | WEPP components → OMS-WWEM | [Ascough et al. 2011](references.md#ascough-et-al-2011), development presentation. | Publication-reported integration; current maintained code/release not established. |
| E13 | WEPP components → WEPS-based WWEM | [Flanagan et al. 2012](references.md#flanagan-et-al-2012), WWEM discussion. | Publication-reported separate integration path and validation difficulties. No inferred continuity to IET. |
| E14 | WEPP 2004.7 → WEPP-HE → VIC–WEPP | [Mao et al. 2010](references.md#mao-et-al-2010), paragraph 11 and coupling description. | Publication-reported extraction and coupling. Component and coupled system are distinct. Exact distributed source package unresolved. |
| E15 | WEPP/SWAT → WQ development generations | [Savabi et al. 2011](references.md#savabi-et-al-2011); [McGehee et al. 2023](references.md#mcgehee-et-al-2023); [author repository](references.md#mcgehee-software-2026). | Established Savabi → Wang → McGehee development succession: McGehee 2023 Table 3, p. 464 and discussion pp. 467–468; public `computeSolublePhosphorusTransport.f90` credits Savabi original code and McGehee September 2021 modifications. Historical file-level deltas remain unaudited. Partial public source and Windows executable do not establish a complete independently reproducible legacy build. |
| E16 | Heterogeneous-resistance WEPP research modification | [Papanicolaou et al. 2018](references.md#papanicolaou-et-al-2018), methods/discussion of added resistance relationships. | Publication-reported; specific code authors, source package, and NSERL release adoption unresolved. Lab-grouped milestone with no parent edge: ancestry through WEPP–3ST1D or directly from NSERL remains possible. |
| E17 | WEPP_CE and CO₂ are separate capabilities in NSERL feature history | [Guo et al. 2021](references.md#guo-et-al-2021); [2024 manual](references.md#nserl-documentation-2024), `wepp-co2.txt`; [Forest/DEP comparison](https://github.com/wepp-in-the-woods/wepp-forest/blob/2257e5aab/docs/nserl-model-change-history.md#capabilities-on-the-nserl-side). | Published feature definitions; CO₂ reader independently inspected in [NSERL `infile.for`, lines 2220–2245](https://github.com/dailyerosion/dep/blob/5e746b578e8999044727fc6a4a50302ccf605bae/src/wepp20240930/infile.for#L2220); channel detachment independently inspected in [NSERL `dcap.for`, lines 179 and 242](https://github.com/dailyerosion/dep/blob/5e746b578e8999044727fc6a4a50302ccf605bae/src/wepp20240930/dcap.for#L179), using `dailykr(ichan)`. Exact first release and experimental-source equivalence unresolved. |
| E18 | WQ chemistry + Forest host → optional Forest WQ build | [Host contract](https://github.com/wepp-in-the-woods/wepp-forest/blob/2257e5aab/docs/specs/source/palouse-wq-host.md), pins WQ `3a0b1752d2a573333e77fb1235633625258124ff`; [release commit](https://github.com/wepp-in-the-woods/wepp-forest/commit/6560e6aee). | Source/build contract and release history inspected. Hillslope chemistry versus watershed water/sediment routing is explicit. No new runtime validation performed. |
| E19 | Moore is not established as a source modifier | [Moore 2004](references.md#moore-2004), abstract and application descriptions. | Reviewed evidence supports input modifications/evaluation, not source modification. This is not proof no private edits ever existed. |
| E20 | Dun's dynamic-storage correction retained; “Miller fix” equivalence unresolved | [NSERL `grna.for`](https://github.com/dailyerosion/dep/blob/5e746b578e8999044727fc6a4a50302ccf605bae/src/wepp20240930/grna.for#L210), repeated `08/11/2008` Dun annotations and active code; [Dobre et al. 2022](references.md#dobre-et-al-2022), PDF p. 8. | Source-confirmed retention of dynamic-storage changes; paper-reported continuing saturation-flag concern. Mary Ellen Miller is not assigned coding credit. |

## Additional direct source audit

| ID | Claim or diagram edge | Evidence and locator | Status / limit |
| --- | --- | --- | --- |
| E21 | Oldest observed NSERL feature presence and unchanged `grna.for` | [Source matrix](source-audit.md#oldest-observed-feature-presence); [retained JSON](artifacts/source-snapshot-audit.json); [script](tools/audit_source_snapshots.py). | Source-confirmed across four DEP imports. 2010.1/2012.8 are release-labeled imports; 2023/2024 explicitly verbatim. Oldest inspected presence is not first release. |
| E22 | DEP local 2024 delta and attribution | [Direct patch audit](source-audit.md#deps-local-derivative-is-small-but-substantive); `eaf67739`, `3daecfac`; older `6a0e5ea0` separately identified. | Nine files, 66 insertions/64 deletions at pinned endpoint; source changes by `akrherz`, including frozen-soil workaround. Does not establish upstream adoption of workaround. |
| E23 | McGehee WQ → Lew chemistry derivative → Forest host | [Direct ancestry/build audit](source-audit.md#wq-has-a-verifiable-additional-fork-and-integration-stage); [retained JSON](artifacts/source-snapshot-audit.json). | Merge base equals upstream HEAD; Forest script consumes `3a0b175` and applies three patches. Source-confirmed integration contract, not a new numerical validation. |

## User-supplied historical placement

| ID | Claim or diagram edge | Evidence and locator | Status / limit |
| --- | --- | --- | --- |
| E24 | WEPP 97.3 → FSWEPP/WEPP-UI | User direction, December 7, 2026 Pacific; [durable branch-anchor requirement](research-brief.md#historical-branch-anchors). | User-supplied branch placement; independent historical source/package verification remains open. Dashed connection. |

## Papanicolaou lab research developments

| ID | Claim or diagram edge | Evidence and locator | Status / limit |
| --- | --- | --- | --- |
| E25 | WEPP-family component → WEPP–3ST1D coupling, 2009–2011 | [Papanicolaou and Ellis 2009](references.md#papanicolaou-and-ellis-2009); [Dermisis et al. 2011](references.md#dermisis-et-al-2011); [Abban et al. 2011](references.md#abban-et-al-2011), ARS technical abstract. | Proposal followed by preliminary watershed application. Publication-reported coupling, not inspected source. The diagram's 2004.7 departure is a schematic family anchor, not a verified parent. Coding roles, public package, maintenance and release adoption unresolved. |
| E26 | WEPP-family component → WEPP–CENTURY / ER architecture, 2014–2016 | [Wacha et al. 2014](references.md#wacha-et-al-2014), abstract; [Papanicolaou et al. 2015](references.md#papanicolaou-et-al-2015), Figures 2–3 / ER methods; [Wilson et al. 2016](references.md#wilson-et-al-2016), Figure 2 / p. 156 and acknowledgments. | Off-the-shelf/loosely coupled WEPP descriptions support a coupled variant. Substantial ER development does not identify which WEPP-core files changed. No parent edge is drawn: ancestry through WEPP–3ST1D or directly from NSERL is unresolved. Public source and release incorporation unresolved; no inferred descent from the 2018 resistance model. |
| E37 | 3ST1D hydraulic design and WEPP rill erosion equations → RILL1D (2010) | [Papanicolaou et al. 2010](references.md#papanicolaou-et-al-2010), ¶¶8–9, 43–44, 55 and eqs. 24–25. Later context in [Brantley et al. 2017](references.md#brantley-et-al-2017), table 3 and [Tennessee Water Resources Research Center 2019](references.md#tennessee-water-resources-research-center-2019), PDF p. 14. | Publication-reported use of two model specifications. The authors describe a new sediment component. Shared source files, the implementation behind the observatory listing and adoption in an NSERL or Forest release remain unverified. |

## Additional shared-collaboration features

| ID | Claim or diagram edge | Evidence and locator | Status / limit |
| --- | --- | --- | --- |
| E27 | Dun/Wu Penman–Monteith ET → NSERL 2004.7 | [Dun 2006](references.md#dun-2006), printed p. 2; [ET source headers](references.md#dun-wu-et-source). | Thesis-reported 2004.7 incorporation, later source-confirmed routines and attribution. Dun/Wu joint authorship and Dun recoding are distinct credits. No direct 2004.7 archive comparison or runtime validation. |
| E28 | Dun/Wu winter hydrology → 2008.907; later fixes evaluated in 2010.1 | [2008 summary](references.md#dun-and-wu-2008), [2010 paper](references.md#dun-et-al-2010), [release notes](references.md#nserl-release-notes); pinned `frostn.for`, lines 11–18. | Official release incorporation and later source attribution. Treat as distinct from percolation/storage changes; first release of every individual winter subfeature is not independently audited. |
| E29 | Wang permanent-channel routing → NSERL 2012.8 | [Wang et al. 2010](references.md#wang-et-al-2010), pp. 120–121; [Wang 2012](references.md#wang-2012); [routing note](references.md#nserl-channel-routing-2017). | Publication-reported research integration into v2008.9; official incorporation in 2012.8 explicitly credits Li Wang. Coding credit is not inferred solely from authorship. No separate Hayami-release claim. |
| E30 | Dun/Wu lateral flow → NSERL 2006.5; Brooks hourly percolation → 2012.8 | [Official release notes](references.md#nserl-release-notes), 2006.5 and 2012.8 sections. | Corrects the former 2008.9 first-incorporation implication. Brooks hourly processing is release-documented; equivalence to every later WEPP-UI change remains unresolved. |

## Reproducing the source observations

In the Forest checkout, inspect the pinned trees without changing branches:

```sh
git show 48c4be0d5:WEPP_Lake_Tahoe_5_15_2020/main.for
git show 48c4be0d5:WEPP_Lake_Tahoe_5_15_2020/contin.for
git show 2257e5aab:docs/nserl-model-change-history.md
git show 2257e5aab:docs/specs/source/palouse-wq-host.md
git log --reverse --format='%h %ad %an %s' --date=short -- WEPP_Lake_Tahoe_5_15_2020 src
```

For the NSERL side, use DEP commit `5e746b578e8999044727fc6a4a50302ccf605bae`, not current `main`, and inspect `src/wepp20240930/main.for`, `grna.for`, and the files named above. Searches for `gwcoeff.txt`, `lr_bf`, and baseflow accounting are useful locators, but absence of one string alone is not a complete whole-program behavior audit.

## Diagram collaboration grouping

At the user’s direction, the teal lane is labeled **FSWEPP/WEPP-UI** to group shared Forest Service/university collaborators. Hall (E01), Dun forest hydrology (E02), and Dun storage changes (E20–E21) appear there with explicit incorporation arrows to NSERL. This grouping does not establish a single historical repository. Dashed within-lane links express the collaboration/research sequence, not proven Git ancestry. The storage contribution joins the NSERL line before the 2010.1 snapshot demonstrating retention of the 2008-attributed correction. NSERL visible nodes are releases/snapshots only; unmarked incorporation junctions are schematic, not additional dated source events.

The shared collaboration now includes Dun/Wu ET (E27), winter hydrology (E28), and Li Wang channel routing (E29). The lateral-flow return joins before 2006.5 (E30), superseding the previous 2008.9 placement. These are features in a collaboration stream, not new fork lanes.

## Rangeland and source-access connections

| ID | Relationship | Evidence | Interpretation and limits |
| --- | --- | --- | --- |
| E31 | WEPP Rangeland: implemented 1993–1995, retained legacy code in 2024 | [Source and official status](references.md#wepp-rangeland-source-and-status). | Historical feature stream within WEPP, not a demonstrated separate repository branch. Retained compiled/called code with limited maintenance; no formal abandonment date established. |
| E32 | WEPP/rangeland research → RHEM 1.x | [Nearing et al. 2011](references.md#nearing-et-al-2011-rhem); [Hernandez et al. 2017](references.md#hernandez-et-al-2017-rhem). | WEPP algorithm derivation and rangeland research continuity documented. Source-access arrow from the rangeland lane is a family-level relationship, not proof that its growth/management code was forked or that any particular release was the parent. |
| E33 | KINEROS/DWEPP contribution to dynamic RHEM; public source import in 2021 | [Public source](references.md#rhem-public-source); [2017 model paper](references.md#hernandez-et-al-2017-rhem). | Direct source-header attribution to Smith, Bulygina and Hernandez. Published 2.x development and later public imports are distinct events; exact historical merges unresolved. |

Dotted, open-arrow links denote **source-code access / adaptation**, distinct from solid incorporation arrows and dashed uncertain ancestry. They identify access to and adaptation of donor code or algorithms, not whole-repository parentage, a specific access date, or permission/license terms. SWAT → early WEPP-WQ uses the same symbol (E15); its chemical routine adaptation is documented more specifically than the exact WEPP Rangeland → RHEM code ancestry. External donor diamonds do not add variant lanes.

| ID | Relationship | Evidence | Interpretation and limits |
| --- | --- | --- | --- |
| E34 | First WEPP publication anchor (1991) → WEPP Rangeland implementation stream | [Laflen, Lane and Foster 1991](references.md#laflen-et-al-1991); legacy implementation evidence E31. | User-requested model-development branch from the first WEPP node. Publication anchor, not an official release or recovered source commit. Does not date the start of the overall WEPP project to 1991. |

| ID | Relationship | Evidence | Interpretation and limits |
| --- | --- | --- | --- |
| E35 | KINEROS 1990 → KINEROS2 FY 2000 web release | [Developer history and ARS release record](references.md#kineros-release-history). | KINEROS2 existed before the web release; 2000 is not its development start. |
| E36 | KINEROS2 runoff code + WEPP specification → DWEPP | [Bulygina et al. 2007](references.md#bulygina-et-al-2007-dwepp), methods p. 999. | Separate explicit DWEPP node, online 2006/print 2007. WEPP 2004.7 is a schematic source-family anchor, not an established parent version. Specification utilized means erosion equations and parameterization; no inference about lack of source access. Later RHEM connection additionally relies on E33. |
