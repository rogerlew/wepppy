# Claim and diagram evidence ledger

Draft audit updated December 7, 2026 Pacific. IDs are stable references for the [report](report.md). A source-presence claim is bounded to the pinned tree. “Repository-reported” means a maintainer comparison or release record was inspected but its full experiment was not rerun. No model binaries were executed for this documentation task.

**Source authority:** use Daily Erosion's verbatim NSERL imports for NSERL source claims and `/Users/roger/src/wepp-forest` at the pinned commits for Forest claims. DEP-local patches are a separate derivative. The user explicitly confirms that groundwater/baseflow is absent from NSERL WEPP; the inspected NSERL entry point also lacks the Forest groundwater coefficient interface.

| ID | Claim or diagram edge | Evidence and locator | Status / limit |
| --- | --- | --- | --- |
| E01 | Hall contributions retained in NSERL and Forest | [DEP NSERL `contin.for`](https://github.com/dailyerosion/dep/blob/5e746b578e8999044727fc6a4a50302ccf605bae/src/wepp20240930/contin.for#L923), `grow.for`, `watdst.for`; [Forest contributor record](https://github.com/wepp-in-the-woods/wepp-forest/blob/2257e5aab/CONTRIBUTORS.md#david-hall-attribution-detail). Explicit March 6–7, 2000 annotations; local Forest `contin.for` inspected. | Source attribution and documented cross-tree corroboration. Active safeguards differ from commented alternatives. No independent Hall fork established. |
| E02 | Forest subsurface-hydrology work became WEPP v2008.9 | [Dun et al. 2009](references.md#dun-et-al-2009), abstract p. 46 and conclusions p. 53. | Publication-reported release identity. It is lateral-flow/percolation work, not the later groundwater reservoir. |
| E03 | WEPP-UI is a hydrologic research variant | [Boll et al. 2015](references.md#boll-et-al-2015). | Publication-supported research identity; exact pre-publication source package/date unresolved. |
| E04 | UI activation path present in NSERL and Forest | [NSERL `main.for`](https://github.com/dailyerosion/dep/blob/5e746b578e8999044727fc6a4a50302ccf605bae/src/wepp20240930/main.for#L116); Forest May 2020 `main.for`, line 161. | Source-confirmed reader presence. Does not establish every algorithm matches the paper or that later Forest modifications were merged upstream. |
| E05 | Groundwater reservoir research by 2013 | [Srivastava et al. 2013](references.md#srivastava-et-al-2013), pp. 603–609. | Publication-reported scientific development; not used to date the later integrated source. |
| E06 | Tahoe baseflow remained post-processing in the 2016 study | [Brooks et al. 2016](references.md#brooks-et-al-2016), pp. 400–401. | Direct published description and recommendation for future integration. Dotted diagram edge denotes scientific lineage. |
| E07 | Integrated baseflow and phosphorus in first Forest source import | [`48c4be0d5` import](https://github.com/wepp-in-the-woods/wepp-forest/tree/48c4be0d57cc895ef43e3cc920ae623e54839455/WEPP_Lake_Tahoe_5_15_2020): `main.for` lines 121–161, `contin.for` lines 1082–1115; locally inspected with `git show`. | Source-confirmed by May 15, 2020. A. Srivastava explicitly credited in code. Exact earlier implementation date unknown. |
| E08 | Shared NSERL baseline, exact Forest fork point unresolved | [Forest comparison](https://github.com/wepp-in-the-woods/wepp-forest/blob/2257e5aab/docs/nserl-model-change-history.md), “Which sources are compared.” | Repository-reported 2014.2 correspondence, not independently recomputed here. NSERL authority for this report is the verbatim DEP import; 2014.2 is now the explicitly drawn inferred Forest branch anchor requested by the user; the direct connection to Srivastava represents source-family ancestry, not derivation of the 2013 publication from a 2014 release; the exact fork date is still unresolved. |
| E09 | First import develops into maintained Forest source | [Pinned Git tree/history](https://github.com/wepp-in-the-woods/wepp-forest/tree/2257e5aab); [2020 integration](https://github.com/wepp-in-the-woods/wepp-forest/commit/ebb27eb1a); [seepage revision](https://github.com/wepp-in-the-woods/wepp-forest/commit/f3459708f); [comparison](https://github.com/wepp-in-the-woods/wepp-forest/blob/2257e5aab/docs/nserl-model-change-history.md). | Git history independently inspected; detailed release validation summarized from repository records, not rerun. |
| E10 | DEP is an NSERL derivative with local changes | [DEP source 2026](references.md#dep-source-2026), verbatim-import commits and pinned `src/README.md`. | Source-distribution and maintainer-described changes: output, SLR, capacities, compiler configuration, frozen-soil workaround. The 2024 local delta is now audited in E22. |
| E11 | WEPP 97.3 → WEPP-WTM | [Oztekin 2000](references.md#oztekin-2000), implementation chapter p. 128 and appendices; [detailed summary](variants/wepp-wtm.md). | Dissertation-reported source changes, not recovered modified source. No NSERL or Forest adoption arrow warranted. |
| E12 | WEPP components → OMS-WWEM | [Ascough et al. 2011](references.md#ascough-et-al-2011), development presentation. | Publication-reported integration; current maintained code/release not established. |
| E13 | WEPP components → WEPS-based WWEM | [Flanagan et al. 2012](references.md#flanagan-et-al-2012), WWEM discussion. | Publication-reported separate integration path and validation difficulties. No inferred continuity to IET. |
| E14 | WEPP 2004.7 → WEPP-HE → VIC–WEPP | [Mao et al. 2010](references.md#mao-et-al-2010), paragraph 11 and coupling description. | Publication-reported extraction and coupling. Component and coupled system are distinct. Exact distributed source package unresolved. |
| E15 | WEPP/SWAT → WQ development generations | [Savabi et al. 2011](references.md#savabi-et-al-2011); [McGehee et al. 2023](references.md#mcgehee-et-al-2023); [author repository](references.md#mcgehee-software-2026). | Established Savabi → Wang → McGehee development succession: McGehee 2023 Table 3, p. 464 and discussion pp. 467–468; public `computeSolublePhosphorusTransport.f90` credits Savabi original code and McGehee September 2021 modifications. Historical file-level deltas remain unaudited. Partial public source and Windows executable do not establish a complete independently reproducible legacy build. |
| E16 | Heterogeneous-resistance WEPP research modification | [Papanicolaou et al. 2018](references.md#papanicolaou-et-al-2018), methods/discussion of added resistance relationships. | Publication-reported; specific code authors, source package, and NSERL release adoption unresolved. Dotted diagram edge. |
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
