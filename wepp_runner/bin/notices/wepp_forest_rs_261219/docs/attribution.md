# WEPP-Forest attribution and source history

Copyright © 2026 Roger Lew, University of Idaho, for original work in
`wepp-forest-rs`. The project license is [GNU AGPL version 3 only](../LICENSE).
The [notice](../NOTICE) travels with the software. Earlier contributors retain
their rights. This page records how their work entered the model.

## How to cite a simulation

Cite [the software](../CITATION.cff) and give the commit from `git rev-parse HEAD`
or the archived version DOI when available. Describe the run files, forcing,
parameters, input versions and relevant output settings. Cite the process
papers and data used in the analysis separately.

A study using hillslope chemistry can use this acknowledgment.

> We used WEPP-Forest (Roger Lew, University of Idaho), derived from USDA
> WEPP and the WEPP-Forest Fortran work of Anurag Srivastava, Roger Lew
> and collaborators.
> Its hillslope water-quality routines adapt the WEPP-WQ Fortran model of
> Ryan P. McGehee and contributors (McGehee, Flanagan and Engel, 2023),
> including earlier work by Reza Savabi and chemical processes from SWAT 2012.

Omit the water-quality sentence for runs without chemistry. Keep the license
and notices with distributed software regardless of the processes used.

## Core WEPP

Credit the USDA Agricultural Research Service, National Soil Erosion
Research Laboratory (NSERL), and the collaborating WEPP scientists and
programmers. The [WEPP User Summary](https://www.ars.usda.gov/ARSUserFiles/50201000/WEPP/usersum2024.pdf)
describes the model and its inputs.

The portions of core WEPP prepared by US federal officers or employees as
part of their official duties are public domain in the United States under
[17 U.S.C. § 101](https://uscode.house.gov/us/usc/t17/s101/) and
[§ 105(a)](https://uscode.house.gov/us/usc/t17/s105/). A federal project
can include material by other authors. Copyright in a derivative work
covers the author's new expression under [§ 103(b)](https://uscode.house.gov/us/usc/t17/s103/).
This project claims no ownership of public-domain material. Check the
provenance of each nonfederal contribution and any applicable source-access
agreement separately.

## WEPP-UI and WEPP-Forest Fortran

Anurag Srivastava implemented the daily groundwater reservoir, baseflow and
deep seepage routines and integrated NSERL 2014.2 changes with his WEPP-UI
work. See [Srivastava et al. (2013)](https://www.fs.usda.gov/rm/pubs_other/rmrs_2013_srivastava_a001.pdf)
for the research, the [May 2020 Forest import](https://github.com/wepp-in-the-woods/wepp-forest/tree/48c4be0d57cc895ef43e3cc920ae623e54839455/WEPP_Lake_Tahoe_5_15_2020)
for the implementation history and the groundwater block in Forest
`src/contin.for` for the author credit. The Rust [continuous driver](../src/continuous/mod.rs)
updates groundwater storage and computes baseflow and deep seepage.

Roger Lew (University of Idaho) contributed to the Fortran implementation,
including [WEPP-WQ integration and calendar-aligned watershed pass routing](https://github.com/wepp-in-the-woods/wepp-forest/commit/e8e55d645891e6cad0726e5e1a2b39ae3f4be9a7)
and [accounting for ice in reported soil water](https://github.com/wepp-in-the-woods/wepp-forest/commit/6147b618dba8807c6072721f52bde4b63e262c27).

**Permission record.** Anurag Srivastava and Roger Lew each retain copyright
in their own original non-core changes. On December 15, 2026, Lew confirmed that Srivastava
authorized distribution of those changes and their Rust translations under
AGPLv3. This records the maintainer's confirmation. It does not assign
ownership, cover other authors' work or authorize a different license.

## WEPP-WQ Fortran

The [WEPP-WQ source published by Ryan P. McGehee](https://github.com/ryanpmcg/WEPP-WQ/tree/d9f50977140e1f66618529a193024da3014ca085)
identifies model version 2022.05.10 and credits McGehee with the original
additions to WEPP and SWAT. The [upstream license](https://github.com/ryanpmcg/WEPP-WQ/blob/d9f50977140e1f66618529a193024da3014ca085/LICENSE)
is the GNU Affero General Public License, version 3. The
[upstream README](https://github.com/ryanpmcg/WEPP-WQ/blob/d9f50977140e1f66618529a193024da3014ca085/README.md)
distinguishes the released chemistry from legacy WEPP files excluded under
its source-access arrangements. The WEPP-WQ grant applies to the material
released under it.

[McGehee, Flanagan and Engel (2023)](https://doi.org/10.1016/j.iswcr.2023.02.002)
describe the multiple-element model, including the earlier Savabi and Wang
stages and adaptations from SWAT 2012. Routine headers preserve more
specific credit. For example, the
[soluble phosphorus routine](https://github.com/ryanpmcg/WEPP-WQ/blob/d9f50977140e1f66618529a193024da3014ca085/SRC/computeSolublePhosphorusTransport.f90)
credits Reza Savabi for the original and Ryan McGehee for the September 2021
changes. The [nutrient mineralization routine](https://github.com/ryanpmcg/WEPP-WQ/blob/d9f50977140e1f66618529a193024da3014ca085/SRC/computeNutrientMineralization.f90)
credits McGehee for the original.

### Which sources reached this port?

1. Roger Lew modified the published chemistry in the [WEPP-WQ derivative](https://github.com/rogerlew/WEPP-WQ/tree/f2a99bf7906db066763f27a8f0bbb65ce84750c3).
   The initial Rust translation used that revision (`f2a99bf`). It includes the
   earlier `3a0b175` snapshot in the [WEPPpy lineage audit](https://github.com/rogerlew/wepppy/blob/c502749515358beb04e4bbe62490955c1d33662f/docs/wepp-feature-lineage/source-audit.md#wq-has-a-verifiable-additional-fork-and-integration-stage).
2. [Forest's assembly script](https://github.com/wepp-in-the-woods/wepp-forest/blob/48e50aa5b3c6bd3d17d820ca565e981163bf1a7a/tools/build_wepp_wq_library.sh)
   applied chemistry, numerical and management patches and supplied a
   replacement soil reader. Forest provided host state and budget routines.
3. On December 12, 2026, Roger Lew translated and modified this assembled
   implementation for continuous Rust hillslopes in [ff61109](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/ff611092d9c8c6cffb917356539d0d74dbf2a215).
   It runs without a Fortran executable. See the
   [process inventory and replay](work-packages/20261212_wq/package.md#source-and-process-inventory).

| Rust implementation | Fortran source or subsequent work |
| --- | --- |
| [Inputs](../src/continuous/wq/input.rs) | Forest manifest and soil reader, WEPP-WQ chemical management and database readers |
| [Daily coupling](../src/continuous/wq/mod.rs) | Forest `contin.for`, WEPP-WQ `chemical.f90` and initialization, adapted to per-element state and mass ledgers |
| [Reactions](../src/continuous/wq/reaction.rs) | Soil temperature, nutrient uptake and cycling, management operations, chemical deposition and pesticide fate |
| [Transport](../src/continuous/wq/transport.rs) | Soluble and sediment-associated transport and enrichment, with mass transfers across elements |
| [Coupled nitrogen](../src/continuous/wq/coupled.rs), [carbon](../src/continuous/wq/carbon.rs) and [surface pools](../src/continuous/wq/surface.rs) | Subsequent [experiments and diagnostics](work-packages/20261212_coupled_n/package.md) in this project |

These implementation credits are separate from scientific validation.
The [WEPPpy evidence ledger](https://github.com/rogerlew/wepppy/blob/c502749515358beb04e4bbe62490955c1d33662f/docs/wepp-feature-lineage/evidence-ledger.md)
records the Forest and WQ histories in E05–E09, E18 and E23. Some source
repositories require access.

## openWEPP and other dependencies

Copyright © 2026 Roger Lew for openWEPP. The [pinned source](https://github.com/rogerlew/openWEPP/tree/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/crates)
supplied parsers, climate and management code and the hillslope erosion
solver. The [vendored files](../third_party/openwepp) retain the
[Apache License 2.0](../third_party/openwepp/LICENSE) and
[original notice](../third_party/openwepp/NOTICE). References to “this
repository” in the imported license refer to openWEPP. Local changes include
event timing, binary pass layouts, parser compatibility and sediment
continuity. Comments identify adaptations in the main source tree.

[Cargo.lock](../Cargo.lock) records exact dependency versions. Retain the
required notices and license texts for dependencies shipped in each distribution.

## Inputs, observations and retained studies

The software grant does not relicense third-party data. Check source terms
before redistributing examples, observations, historical Fortran excerpts
or [archived project inputs](../diagnostics/hillslopes/README.md).
For example, the [residue carbon study](work-packages/20261212_residue_carbon/package.md)
records the authors, modifications and CC BY 4.0 terms for its data extract.
See the [public release plan](software-management.md) for the review process.
