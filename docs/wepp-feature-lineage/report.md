# WEPP features and forks: a research lineage

**Research draft — updated December 7, 2026 Pacific.** Central focus: the shared FSWEPP/WEPP-UI collaboration and the WEPP-Forest lineage, including groundwater/baseflow development. This is an evidence-based working history, not a complete census of every private WEPP modification. Source availability and maintenance statements describe the inspected snapshots. The [evidence ledger](evidence-ledger.md) records the support and limits of the principal claims. The [direct source audit](source-audit.md) adds a reproducible comparison of four NSERL snapshots, DEP patches, and WQ ancestry.

The lineage has two central paths: NSERL's release/snapshot history and the Forest Service/university development stream represented by FSWEPP/WEPP-UI and WEPP-Forest. Hall's numerical fixes, Dun's forest hydrology and storage correction, and UI functionality were shared back into NSERL. Groundwater/baseflow belongs to the WEPP-Forest line and was not incorporated into NSERL. The clearest Forest repository milestone is its May 15, 2020 source import: it already contains groundwater/baseflow and phosphorus handling. Subsequent commits establish a separately maintained Forest implementation. [Forest repository 2026](references.md#forest-repository-2026), [Dun et al. 2009](references.md#dun-et-al-2009).

**Source references:** direct NSERL code comparisons use [Daily Erosion’s preserved imports](references.md#dep-source-2026), with the 2023 and 2024 imports explicitly identified as verbatim; the historical 2014.2 branch anchor uses the repository-reported Frankenberger archive comparison (E08); Forest is represented by the local `~/src/wepp-forest` checkout at pinned commits. The [Forest-versus-NSERL model-change history](https://github.com/wepp-in-the-woods/wepp-forest/blob/2257e5aab/docs/nserl-model-change-history.md) is the detailed companion to this synthesis. Groundwater/baseflow is a Forest-lineage addition and is not in NSERL WEPP; the report does not draw an upstream-incorporation arrow for it.

## 1. Scope and terminology

A **variant** is a computational implementation with changed source, extracted WEPP routines, or a distinct coupling architecture. A **fork** is a source-development lineage; it need not have originated as a GitHub fork. A research variant may later be incorporated into an upstream release and cease to be a useful separate distribution category.

An interface, scenario database, or input-parameter adjustment does not alone establish a source variant. Disturbed WEPP, GeoWEPP, and WEPPcloud should be recorded as application/interface layers unless a particular underlying executable is identified. WEPP-UI here means **University of Idaho**, not simply “user interface.”

Four dates should be kept separate: implementation, publication, source import, and release. “Main branch” must name its repository: NSERL's model line and the WEPP-Forest default branch are different destinations. Authorship, programming, scientific design, evaluation, and funding are different roles. A paper's author list is not a list of programmers.

Evidence labels used here are **source-confirmed**, **publication-reported**, **repository-reported**, **user-supplied**, and **unresolved**. Source confirmation establishes presence in an inspected snapshot; it does not necessarily establish the first implementation date or equivalence to the published experiment.

## 2. Variant inventory

The inventory follows the ten lanes in the diagram, in the same order. A lane groups related development generations; it is not necessarily one repository or one executable. Groundwater/baseflow is part of the WEPP-Forest lane. Lew's chemistry derivative is a later stage on the WEPP-WQ lane, with a separate incorporation connection into Forest.

| Diagram lane | Development history | Source status and classification |
| --- | --- | --- |
| WEPP-WTM | Oztekin's water-table, drainage, subirrigation, capillary-rise and water-balance changes to WEPP 97.3; dissertation 2000 | Substantial publication-reported source variant. Dissertation archived; complete modified source and upstream adoption unresolved. [Detailed treatment](variants/wepp-wtm.md). E11. |
| Daily Erosion | NSERL 2010.1 source imported in 2014, followed by local operational changes; a later NSERL 2024 import also enters this line | Confirmed derivative. Distinguish verbatim NSERL imports from DEP output, capacity and frozen-soil patches. E10, E21–E22. |
| NSERL WEPP | Release/snapshot nodes: 97.3, 2004.7, 2008.9, 2010.1, 2012.8, 2014.2, 2023.017 and 2024.204 | Upstream reference line. Contribution returns join the line before the relevant release/snapshot; they are not separate release nodes. DEP supplies the directly audited snapshots; the Forest comparison supplies the historical 2014.2 baseline evidence. E01–E04, E08, E17, E21. |
| FSWEPP/WEPP-UI | Shared Forest Service/university collaboration, placed as a branch from 97.3; Hall numerical fixes, Dun forest hydrology and storage correction, and UI hydrology | A grouped contribution stream containing source modifications and interface/research collaboration. FSWEPP itself is not classified as a separate executable fork. WEPP-UI means University of Idaho. E01–E04, E20–E21, E24. |
| WEPP-Forest | NSERL 2014.2 anchors the inferred source branch into Srivastava baseflow research; Tahoe post-processing, May 2020 integrated import, later Forest revisions and optional WQ host follow on one lane | Confirmed maintained source lineage from the inspected Git history. The 2013/2016 studies are earlier scientific milestones within that lineage, not additional forks. Historical wepp-lt/Lake Tahoe naming refers to this line. E05–E09, E18, E23. |
| WEPP-WQ | Savabi's early integration, Wang's intermediate contributions, McGehee's expanded implementation, and Lew's December 2026 chemistry derivative | Established development succession, with direct Git ancestry for the McGehee-to-Lew stage. McGehee distributes partial source and executables; Forest's optional host consumes the later chemistry derivative. E15, E23. |
| WEPP-HE / VIC | WEPP-HE extracted from WEPP 2004.7; VIC coupling published in 2010 | One diagram lane for two related objects: a reusable erosion component and a coupled hydrology/erosion system. Distributed source package unresolved. E14. |
| OMS-WWEM | WEPP, WEPS and RZWQM2 components assembled through OMS; reported 2011 | Publication-reported modular integration. Current maintained source/release unresolved. The diagram's dashed departure identifies a source family, not a verified parent release. E12. |
| WEPS-based WWEM | WEPP water-erosion components incorporated into the WEPS framework; reported 2012 | Separate integration path from OMS-WWEM. Subsequent releases and maintenance unresolved; no inferred continuity to IET. E13. |
| Flow resistance | Papanicolaou and colleagues' space/time-varying resistance treatment; published 2018 | Publication-reported research modification. Source package, individual coding roles and adoption into an official release unresolved. E16. |

Two named developments are better tracked initially as **NSERL feature histories**: **WEPP_CE** concerns temporally variable channel erosion parameters, whereas **WEPP-CO₂** concerns crop response to atmospheric CO₂. They are not synonyms. Direct inspection finds both capabilities in the 2023.017 NSERL import, retained in 2024, but the exact first incorporating release and equivalence to each experimental code remain to be established. [Guo et al. 2021](references.md#guo-et-al-2021), [NSERL documentation 2024](references.md#nserl-documentation-2024), E17.

### WEPP-WQ development within the shared lane

McGehee's WEPP-WQ is an extensive revision of the earlier model. His paper identifies **WEPP-WQ.2013** with Savabi et al. (2011), **WEPP-WQ.2016** with Wang (2016), and **WEPP-WQ.2022** with the implementation published in 2023. Table 3 compares all three with WEPP 2012.8; the discussion explicitly credits the preceding Savabi work and Wang's smaller code contributions. The diagram condenses this sequence into the early Savabi and later McGehee milestones. [McGehee et al. 2023](references.md#mcgehee-et-al-2023), Table 3, p. 464 and discussion pp. 467–468; E15.

The public source corroborates this continuity: `computeSolublePhosphorusTransport.f90` credits Savabi with original code and McGehee with September 2021 modifications, including refactoring and added transport calculations. McGehee expanded multiple-OFE chemistry and modernized the implementation. [Pinned routine header](https://github.com/ryanpmcg/WEPP-WQ/blob/d9f50977140e1f66618529a193024da3014ca085/SRC/computeSolublePhosphorusTransport.f90#L3-L15). The remaining ancestry questions concern exact historical packages and file-level changes, not whether McGehee started from scratch.

Lew's December 2026 chemistry derivative is a further source fork. Its incorporation into the optional Forest host is shown as a connection between the WQ and Forest lanes, rather than a separate variant lane. The [source audit](source-audit.md#wq-has-a-verifiable-additional-fork-and-integration-stage) establishes the consumed pin and the additional host patches. E18, E23.

## 3. WEPP-Forest lineage

### FSWEPP/WEPP-UI contributions and returns to NSERL

The shared FSWEPP/WEPP-UI lane begins at WEPP 97.3 in the historical schematic (E24). It groups Hall, Dun, Wu, Elliot, Robichaud, Boll, Brooks, Crabtree and Steenhuis across related Forest Service/university work. It represents a collaboration and contribution stream, not a claim that every participant used one repository.

Dun and colleagues modified WEPP 2004.7's percolation and subsurface lateral-flow treatment; their paper identifies the resulting model as v2008.9. Restrictive-layer conductivity, anisotropy, and delivery of lateral flow to channels were important to representing forest watersheds. The paper also states a remaining limitation: deep groundwater did not exchange with streamflow. Thus, these changes should not be relabeled as the later groundwater/baseflow addition. [Dun et al. 2009](references.md#dun-et-al-2009), pp. 46, 53; E02.

Source attribution supports Shuhui Dun's implementation role, with Joan Wu, Elliot, NSERL staff, and other collaborators contributing to the wider research program. That attribution is stronger than inferring a programmer from first or corresponding authorship. David Hall's numerical contributions provide another example of Forest Service work incorporated into NSERL: explicit March 2000 annotations survive in `contin.for`, `grow.for`, and `watdst.for`. They establish contributions, not a separately maintained Hall fork. E01.

The 2015 WEPP-UI study addressed variable-source-area hydrology, lateral flow, and the consequences of using multiple OFEs with daily versus shorter timesteps. The published date does not imply all implementation began in 2015. The `wepp_ui.txt` activation path survives in the 2020 Forest import and in DEP’s release-labeled 2012.8 NSERL `main.for` and both later verbatim imports. This tightens the oldest observed source evidence, without establishing the first release. It confirms shared functionality; it does not show that every later Forest change to that path was incorporated upstream. [Boll et al. 2015](references.md#boll-et-al-2015); E03–E04.

### The 2014.2 source branch and groundwater/baseflow development

The diagram uses the NSERL **2014.2 snapshot as the inferred source anchor for WEPP-Forest**, with the branch connecting directly to the Srivastava baseflow milestone. The source anchor and the scientific milestone describe different aspects of ancestry: the study was published in 2013, and the comparison to the 2014.2 source archive does not date its original implementation.

Srivastava and colleagues' 2013 work supplied a groundwater-reservoir approach for streamflow simulation. The Lake Tahoe study subsequently used baseflow post-processing and explicitly recommended moving it inside WEPP. Consequently, the papers establish a scientific development sequence, while the repository establishes a later implementation milestone. The FSWEPP/WEPP-UI paper is a separate 2015 milestone connected to the integrated Forest implementation, rather than the starting date of baseflow research. [Srivastava et al. 2013](references.md#srivastava-et-al-2013), [Brooks et al. 2016](references.md#brooks-et-al-2016), pp. 400–401; E05–E06.

### Integrated groundwater is present at the first Git import

Commit `48c4be0d5` on May 15, 2020 imports `WEPP_Lake_Tahoe_5_15_2020/`. Its `main.for` reads `gwcoeff.txt`, `phosphorus.txt`, and `wepp_ui.txt`; `contin.for` contains explicit A. Srivastava annotations for groundwater storage, baseflow, deep seepage, and hillslope-pass accounting. These are direct source observations. They establish integration **by** that date, not the exact date the routines were first written. [Forest repository 2026](references.md#forest-repository-2026); E07.

The source evidence behind the diagram's 2014.2 branch anchor is the repository-maintained comparison with Jim Frankenberger's archive: 439 of 466 initial Forest Fortran/include files match after line-ending normalization. This supports the inferred source baseline used in the figure. The exact fork date and intervening pre-2020 integration history remain unresolved. E08.

### Forest becomes a separately maintained implementation

The 2020 history records source changes by Srivastava and Roger Lew, including soil-profile mapping, seepage, snow controls, climate handling, and build integration. Later releases add capacity and numerical repairs, burn-severity and revegetation behavior, more explicit runoff components, and channel-water/sediment accounting. The repository's historical comparison documents these changes against NSERL snapshots through Forest release 261121; it should be read as a pinned comparison, not a claim that every later release behaves identically. E09.

By the inspected December 2026 snapshot, Forest also has an optional WQ build. Git ancestry confirms that its pinned chemistry source is Roger Lew’s derivative of McGehee WQ; Forest then applies three additional coupling/input patches. [Source audit](source-audit.md#wq-has-a-verifiable-additional-fork-and-integration-stage), E23. The host documentation distinguishes hillslope chemistry from watershed water/sediment routing. It would be inaccurate to describe that build simply as complete watershed nutrient routing or as the original WEPP-WQ executable. E18.

WEPPcloud is the surrounding modeling platform. Its published model description explains automated input creation and application workflows; the platform and Forest executable need separate version records. A change in a soil lookup, climate product, watershed delineation, or orchestration code can alter a result without changing the WEPP source. [Lew et al. 2022](references.md#lew-et-al-2022).

## 4. Feature origins and incorporation

| Feature | Origin/credit and dates | NSERL incorporation | Forest incorporation | Evidence |
| --- | --- | --- | --- | --- |
| Numerical safeguards | David Hall; integration annotations by Flanagan, March 2000 | March 2000 integration annotations; retained in inspected 2024 source. Diagram return enters before the next displayed release, 2004.7, rather than dating incorporation to 2004 | Retained source attributions | E01 |
| Forest percolation and lateral-flow routing | Dun and collaborators; v2008.9, paper 2009 | Return joins before the publication-identified 2008.9 release | Part of inherited forest-hydrology background; exact initial merge requires historical audit | E02 |
| Hourly/UI hydrology | Boll, Brooks, Crabtree, Dun, Steenhuis; paper 2015 | `wepp_ui.txt` reader present in release-labeled 2012.8 import and later verbatim imports | Reader present in May 2020 import; later Forest path diverges | E03–E04 |
| Dynamic infiltration storage during percolation | Explicit S. Dun source annotation dated `08/11/2008` | Complete `grna.for` identical after line-ending normalization across inspected 2010.1, 2012.8, 2023, 2024 snapshots | Related inherited hydrology; exact behavior must be compared by version | E20 |
| Groundwater storage/baseflow/deep seepage | Srivastava source attribution; scientific studies 2013/2016 | **Not in NSERL WEPP.** Use the verbatim DEP baseline; its entry point lacks the Forest groundwater interface | Source-confirmed by May 2020 | E05–E07 |
| Concentration-based phosphorus handling | Already in May 2020 import; implementation details recorded in Forest history | Same coefficient reader not found in inspected NSERL `main.for` | Inherited, later routing/mass corrections; distinct from full WQ chemistry | E07, E09 |
| Post-fire conductivity, revegetation, runoff timing and channel repairs | Forest source/release histories, especially 2020–2026 | No general upstream-adoption claim | Documented Forest features and fixes; identify exact release for comparisons | E09 |
| Controlled drainage, subirrigation, water table and capillary rise | Oztekin 2000, WEPP-WTM | Not established; similar later drainage research is not proof of transfer | Not established | E11 |
| Extracted erosion engine | WEPP-HE from v2004.7; Mao et al. 2010 coupling | Extraction of an existing engine, not evidence of reintegration | No transfer established | E14 |
| Chemical sourcing/transport | Savabi initial integration; Wang intermediate contributions; McGehee 2022 implementation/paper 2023; Lew chemistry derivative 2026 | NSERL-associated development; complete package adoption into a particular standard release not established | Optional later integration source-confirmed, with scope limits | E15, E18 |
| Dynamic channel erodibility and critical shear | Guo, Srivastava, Flanagan 2021, WEPP_CE | Active daily-erodibility code present in 2023.017 and 2024; first release unresolved | Do not assume equivalence to Forest's separate channel changes | E17 |
| CO₂-sensitive crop response | NSERL experimental feature documented in 2024 | Reader present in 2023.017 and 2024; 2024 manual documents multi-OFE limitation | Comparison reports entry points absent in Forest 261121 | E17 |

The “Miller fix” needs a narrower formulation. The inspected NSERL source retains Dun's dynamic-storage changes, and the entire `grna.for` is unchanged across four preserved snapshots. E21. Dobre et al. (2022), however, still discuss an infiltration flag identified by Miller et al. (2011) as a possible contributor to wet-climate runoff overprediction. Presence of one correction therefore does not prove complete resolution of every saturation-related infiltration problem. Credit the code author supported by source, and retain the exact correspondence between the paper's issue and the source correction as unresolved. E20.

## 5. Branch and incorporation history

The diagram is the organizing map for this report. NSERL's blue lane contains only official releases or source snapshots. The teal FSWEPP/WEPP-UI lane groups shared collaborators and their contributions. All groundwater/baseflow and subsequent WEPP-Forest milestones occupy the purple Forest lane. Selected contributors appear beneath each lane name; section 6 distinguishes implementation, research and reporting roles.

![WEPP lineage showing release snapshots, research variants and contribution returns](figures/lineage-timeline.svg)

[Open the full-size SVG](figures/lineage-timeline.svg) · [PNG version](figures/lineage-timeline.png) · [Evidence ledger](evidence-ledger.md)

**NSERL returns.** Curved arrows join the NSERL line without creating another release node. Hall's March 2000 fixes enter before the next displayed release, 2004.7; Dun's forest hydrology enters before 2008.9; the 2008-attributed storage correction enters before the inspected 2010.1 snapshot; UI functionality enters before the 2012.8 snapshot. These are incorporation relationships and evidence bounds, not four newly established merge dates. E01–E04, E20–E21.

**Forest ancestry.** FSWEPP/WEPP-UI branches from 97.3 (E24). The inferred NSERL 2014.2 branch connects directly to Srivastava baseflow, followed by Tahoe post-processing, the integrated May 2020 import, subsequent Forest revisions and the optional WQ host. The 2014.2 source correspondence supports the branch anchor (E08); the 2013 study retains its publication date in the label. Its placement to the right of 2014.2 makes the source-family relationship legible and does not mean that a 2014 release produced a 2013 study. FSWEPP/WEPP-UI also connects to the integrated Forest source. Baseflow has no return connection to NSERL. E03, E05–E09.

**Other branches and incorporations.** WTM departs from 97.3; WEPP-HE/VIC departs from 2004.7. DEP starts with the 2010.1 source imported in 2014 and later receives the 2024 snapshot. The WQ lane condenses the Savabi–Wang–McGehee development sequence, then shows Lew's derivative entering the Forest WQ host. OMS-WWEM, WEPS-based WWEM and flow resistance retain separate lanes, with no asserted return into an NSERL release. The dashed departures for early WQ, both WWEM paths and flow resistance identify a source family rather than verifying the depicted parent release. E10–E16, E18, E21–E23.

**Symbols and dates.** Filled circles mark source milestones; hollow circles mark publications or reported versions. Solid lines indicate documented lineage or component derivation, arrowheads indicate incorporation, and dashed lines represent research continuity, user-supplied placement or unresolved source ancestry. A dashed WQ research sequence does not negate the published Savabi-to-McGehee development history. Publication, release, implementation and import dates remain distinct. Horizontal spacing is schematic, and endpoints show the last evidence depicted rather than project termination. Evidence IDs connect the figure to the [ledger](evidence-ledger.md).

The figure is reproducible from its [event and edge dataset](figures/lineage-timeline.json) and [Graphviz renderer](tools/render_lineage_timeline.py). The generated [DOT source](figures/lineage-timeline.dot) is retained. Rendering uses Graphviz 16.1.2 and fixed positions.

## 6. People, institutions, dates, and funding

### Contributor map

Affiliations below are tied to the cited publication or repository period. They should not be read as current employment records.

| People | Institution/period supported here | Role and attribution boundary |
| --- | --- | --- |
| Dennis Flanagan; Jim Frankenberger | USDA-ARS NSERL, papers and source records spanning the forest collaboration and later releases | Maintenance, integration, and research contributions; association with a paper does not by itself establish release adoption. E01–E04, E17. |
| Shuhui Dun; Joan Q. Wu | Washington State University, 2009 paper | Dun has direct source-edit attributions; Wu is a research collaborator and appears in source authorship/verification records. E02–E03, E20. |
| William J. Elliot; Peter Robichaud; Robert Brown | Forest Service RMRS, 2009 paper | Forest research and application collaboration. Do not assign all model edits to these authors. E02. |
| David Hall | Forest Service, Moscow, source contributor record | Named numerical contributions retained upstream, March 2000. E01. |
| Jan Boll; Erin Brooks; Brian Crabtree; Tammo Steenhuis | WEPP-UI publication team, 2015; individual institutional assignments require further verification | Hydrology formulation and evaluation; specific programming assignments beyond direct source credits remain to be audited. E03. |
| Anurag Srivastava | Groundwater study team 2013; University of Idaho in 2021/2022 papers; source-import author 2020 | Direct baseflow/deep-seepage implementation credit and subsequent source changes. E05–E07, E09. |
| Mariana Dobre | University of Idaho, Tahoe/WEPPcloud publications 2016/2022 | Model development/application and evaluation; publication role does not automatically establish Fortran edits. E06; Lew et al. 2022. |
| Roger Lew | University of Idaho, WEPPcloud paper 2022; Forest Git history 2020 onward | Platform development, directly recorded Forest source/build/release changes, and December 2026 WQ chemistry derivative. E09, E18, E23. |
| Tekin Oztekin; Larry C. Brown; Norman R. Fausey | Ohio State/USDA drainage research, dissertation 2000 and follow-up 2004 | Oztekin documents implementation; Brown/Fausey research and advising roles require differentiation from individual coding credit. E11. |
| J. C. Ascough II; Flanagan; C. C. Truman; O. David | USDA-ARS/OMS collaboration, 2011 | OMS-WWEM publication team; module-by-module author audit remains open. E12. |
| Flanagan; Chi-hua Huang; Douglas Smith; Gary Heathman | NSERL reporting team, 2012 | Authors of the report describing WEPS-based WWEM; shown as its reporting team, not verified individual implementers. E13. |
| Dazhi Mao; Keith Cherkauer; Flanagan | Purdue/NSERL, 2010; Mao paper notes subsequent Waterborne Environmental affiliation | WEPP-HE/VIC coupling research. E14. |
| M. Reza Savabi and early WQ team; L. Wang; Ryan McGehee, Flanagan, Bernard Engel | USDA-ARS/Purdue, 2011–2023 publication lineage | Savabi initial code, Wang intermediate contributions, and McGehee extensive revision are explicitly connected by the 2023 paper and source headers. Lew’s later derivative is recorded separately in his contributor row and E23. E15. |
| Tian Guo; Srivastava; Flanagan | Purdue, Idaho, NSERL, 2021 | Channel-erosion modification study. E17. |
| Papanicolaou, Abban, Dermisis, Giannopoulos, Flanagan, Frankenberger, Wacha | Tennessee, McNeese State, NSERL, USDA laboratory in Ames, 2018 paper | Heterogeneous-resistance research team; exact coding responsibilities unresolved. E16. |
| Daryl Herzmann / DEP maintainers | Daily Erosion Project source history | Keep DEP-local modifications separate from inherited Hall `DEH` annotations. The inspected 2024 patches are by `akrherz`, November 6–7, 2024; distinguish from legacy Hall `DEH` changes. E10, E22. |

### Funding evidence

Funding is recorded at the scope acknowledged by a source. An institutional affiliation, repository owner, or coauthor is not evidence of sponsorship. Publication year is not an award period.

| Supported work | Sponsor/program and identifier | Date evidence and limitations |
| --- | --- | --- |
| WEPP-WTM dissertation research | Gaziosmanpasa University; OARDC **Hatch H-965**; Ohio State department; Ohio Sea Grant; North Central Regional Water Resources Research Institute; International Program for Water Management in Agriculture; Overholt program | Acknowledgments, dissertation p. v, 2000. No amounts, award periods, or feature-specific allocations recovered. [Full funding record](variants/wepp-wtm.md#acknowledged-financial-support). |
| Priest River groundwater/baseflow study | **USFS National Fire Plan** | Srivastava et al. 2013, p. 609. RMRS data provision is separately acknowledged. Award number and period not stated in the inspected passage. |
| Lake Tahoe study | **Southern Nevada Public Land Management Act, Round 7** | Brooks et al. 2016, p. 401, acknowledgment. Do not extend this support automatically to all later Forest maintenance. |
| WEPP_CE channel-erosion research | **USDA-NRCS, ARS-NRCS Interagency Agreement 60-5020-8-003**, through USDA-ARS; Purdue Agricultural & Biological Engineering | Guo et al. 2021, funding acknowledgment. Amount and exact performance dates not recovered. |
| WEPP-UI, early forest-hydrology work, later Forest maintenance, DEP, WWEM, VIC–WEPP, WQ, heterogeneous resistance | Not yet verified at award level in this draft | Their research is documented, but funding records remain open. Do not infer support from the USDA name or institutional employment. |

The most useful next funding step is to recover acknowledgments and award/project records for each transition in the Forest lineage, especially the interval between the baseflow papers and the first source import. That would distinguish support for science development, field data, implementation, and ongoing maintenance.

## 7. USDA consolidation and open-science context

The [completed companion section](usda-model-consolidation-and-open-science.md) traces the combined wind/water initiative, the two WWEM paths, shared services/IET, and ARS's broader integration strategy. It also documents federal, USDA, and ARS software-sharing and reproducibility policy with effective dates and a consolidated bibliography.

For lineage purposes, distinguish consolidation of scientific components from consolidation of interfaces and databases. Similarly, federal access to code, public source availability, reuse permissions, and reproducibility are separate questions. Neither a policy objective nor an agency-affiliated paper demonstrates that an implementation was publicly released. The WQ repository's historical distribution constraints illustrate why release status must be documented per package and date. E15.

## 8. Unresolved questions and next audit

1. **Exact Forest ancestry:** recover pre-2020 source packages and correspondence that date integration of UI hydrology, groundwater, and phosphorus. Preserve the distinction between the research sequence and Git history.
2. **First NSERL releases:** source bounds now extend to 2010.1 for Dun’s routine, 2012.8 for the UI switch, and 2023.017 for CO₂/channel erodibility. Recover intervening release archives to identify first incorporation; do not treat oldest observed snapshots as first releases.
3. **Miller issue:** identify the exact published test/version and compare its saturation flag with the active Dun correction. The current evidence supports Dun's code attribution and upstream retention, not a universal “fixed” verdict.
4. **WTM recovery:** locate Oztekin's modified source and any distribution agreement; compare later tile-drainage implementations before asserting adoption.
5. **WWEM fate:** locate repositories, final reports, delivery records, or an explicit termination/supersession statement. Publication silence does not establish abandonment.
6. **Research variants:** recover the heterogeneous-resistance package, VIC coupling source, and other reported modifications such as pesticide transport. Determine which are independent executable lineages versus extensions incorporated upstream.
7. **WQ historical packages:** recover the Savabi and Wang source snapshots for file-level comparison with McGehee. Their development succession is established; exact historical deltas, complete build reproducibility and validation scope still need separate records.
8. **Funding and credit:** complete award-level attribution and distinguish implementation from science, evaluation, maintenance, and interface development.

## 9. References and supporting evidence

The [consolidated bibliography](references.md) supplies publication details, URLs, and pinned software references. The [claim and diagram ledger](evidence-ledger.md) supplies locators and confidence; the [source-audit chapter](source-audit.md) links the retained machine-readable evidence and reproduction script. The [WEPP-WTM chapter](variants/wepp-wtm.md) includes the detailed algorithmic summary and links to the unchanged [archived dissertation](references/oztekin-2000-wepp-wtm-dissertation.pdf).
