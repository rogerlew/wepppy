# Source audit: NSERL, DEP, Forest, and water quality

Audit date: **December 7, 2026 Pacific**. This chapter strengthens the [lineage report](report.md) with direct Git-tree observations. It uses DEP's preserved imports for NSERL and the local Forest checkout for Forest, as requested. No working branch was changed and no model was compiled or executed.

## Repositories and reproducibility

The existing `/Users/roger/src/dep` checkout was fetched without changing its working tree. Two additional repositories were cloned:

| Local directory | Repository and role | Pinned source |
| --- | --- | --- |
| `~/src/dep` | `dailyerosion/dep`: NSERL imports plus separately identified DEP patches | Four imports below; DEP comparison endpoint `c09a9b01f220e01af18580a3d046b204bbe61c51` |
| `~/src/wepp-forest` | `wepp-in-the-woods/wepp-forest`: Forest implementation | Initial source `48c4be0d5`; documentation/build contract `2257e5aab` |
| `~/src/WEPP-WQ` | `ryanpmcg/WEPP-WQ`: McGehee distribution | `d9f50977140e1f66618529a193024da3014ca085` |
| `~/src/WEPP-WQ-forest` | `rogerlew/WEPP-WQ`: chemistry derivative consumed by Forest | Forest build pin `3a0b1752d2a573333e77fb1235633625258124ff`; inspected clone HEAD `5f9a834` |

Run the [audit script](tools/audit_source_snapshots.py) with Python's standard library and Git:

```sh
python3 docs/wepp-feature-lineage/tools/audit_source_snapshots.py --source-root "$HOME/src"
```

The [retained JSON](artifacts/source-snapshot-audit.json) contains full commit IDs, commit dates, internal model versions, source-file counts, marker locations, normalized hashes, DEP diff counts, and WQ ancestry. It scans `.for`, `.f`, `.f90`, and `.inc` files recursively under each specified source directory. It excludes whole-line comments from executable marker searches; the Dun date is deliberately a comment-attribution search. Text markers locate implementation evidence but do not establish numerical equivalence of entire models.

## Model dates differ from repository import dates

| DEP directory | Internal `inidat.for` version | Import commit | Git import date | Provenance wording |
| --- | --- | --- | --- | --- |
| `wepp2010.1` | `2010.1` | [`6868591b`](https://github.com/dailyerosion/dep/commit/6868591b) | October 20, 2014 | Source import; commit does not explicitly use “verbatim” |
| `wepp2012-src` | `2012.8` | [`ede650f8`](https://github.com/dailyerosion/dep/commit/ede650f8) | November 16, 2015 | Source import; commit does not explicitly use “verbatim” |
| `wepp20230117` | `2023.017` | [`29c9807f`](https://github.com/dailyerosion/dep/commit/29c9807f7eddebaca08fe73034f9062cfb7357ea) | May 5, 2023 | Explicitly described as verbatim |
| `wepp20240930` | `2024.204` | [`5e746b57`](https://github.com/dailyerosion/dep/commit/5e746b578e8999044727fc6a4a50302ccf605bae) | November 6, 2024 | Explicitly described as verbatim |

The September 2024 directory name and internal `2024.204` banner are different identifiers. Neither should silently replace the other. For older imports, this audit establishes the contents of DEP's preserved release-labeled snapshot; it has not compared them with an independently recovered original distribution archive.

## Oldest observed feature presence

“Present” refers to the named source construct, not every possible implementation of an equivalent process. A dash means the named construct was not found. These are the oldest **inspected** snapshots, not a claim about the first release ever to contain the feature.

| Source construct | 2010.1 | 2012.8 | 2023.017 | 2024.204 | Forest May 2020 |
| --- | --- | --- | --- | --- | --- |
| `wepp_ui.txt` activation | — | Present | Present | Present | Present |
| `wepp-co2.txt` input | — | — | Present | Present | — |
| Channel `dailykr(ichan)` calculations | — | — | Present | Present | — |
| `gwcoeff.txt` groundwater input | — | — | — | — | Present |
| `gwstrv3` groundwater storage accounting | — | — | — | — | Present |
| `phosphorus.txt` concentration input | — | — | — | — | Present |
| Dun `08/11/2008` dynamic-storage annotations | Present | Present | Present | Present | Present |

The NSERL line lacks the Forest groundwater/baseflow addition. The source matrix corroborates that distinction across all four inspected snapshots, while the Forest import contains both the coefficient reader and reservoir accounting. This is stronger evidence than absence of a single input filename. It still does not turn a text scan into a complete audit of every hydrologic pathway.

For UI hydrology, source presence predates the 2015 paper in the release-labeled 2012.8 snapshot. CO₂ input and daily channel erodibility are already in the January 2023 import, so the report's earlier “by 2024” bound can be tightened to **by the inspected 2023.017 source**. The 2024 `soil.for` also carries `_byAnu_20200130` annotations around `dailykr` setup, while `dcap.for` uses that quantity in active detachment calculations. That is source attribution to an earlier development date, not proof of a public 2020 release. [NSERL `soil.for`](https://github.com/dailyerosion/dep/blob/5e746b57/src/wepp20240930/soil.for#L1192), [NSERL `dcap.for`](https://github.com/dailyerosion/dep/blob/5e746b57/src/wepp20240930/dcap.for#L179).

### Dun's infiltration routine is unchanged across the four NSERL snapshots

After CRLF-to-LF normalization, the complete `grna.for` file has the same SHA-256 in all four imports:

```text
59cd0c46c61cbc3f314457eaa2cdfe2cc1350947b30f3b95b3006d6675d3e842
```

The inspected code contains Dun's dynamic-storage annotations and active `Kagmin` calculations; the old fixed `perest` additions are commented out. This supports unchanged retention of this **routine** from the preserved 2010.1 snapshot through the preserved 2024 snapshot. It does not establish unchanged caller inputs, include variables, compiler behavior, or full-model infiltration results. The precise relationship to the Miller saturation-flag issue remains a separate question. [2010.1 `grna.for`](https://github.com/dailyerosion/dep/blob/6868591b/src/wepp2010.1/grna.for#L210), [2024 `grna.for`](https://github.com/dailyerosion/dep/blob/5e746b57/src/wepp20240930/grna.for#L210).

## DEP's local derivative is small but substantive

The September 2024 source directory differs from its verbatim import in **nine files, 66 inserted lines and 64 deleted lines** at the pinned DEP endpoint. These are raw Git line counts, including comments and build files, not a measure of scientific importance. Two commits account for the changes:

| Commit / author / date | Changes verified in the diff | Interpretation |
| --- | --- | --- |
| [`eaf67739`](https://github.com/dailyerosion/dep/commit/eaf67739e4142967b0b19d31daefd9a35db19187), `akrherz`, November 6, 2024 | Eight files: compiler/build configuration, forced daily output, output format/content changes, `mxslp` 20→100, `mxtlsq` 30→300 | Mostly operational output and capacity changes, distinct from the imported NSERL model |
| [`3daecfac`](https://github.com/dailyerosion/dep/commit/3daecfacf9c2d0bbbf706152eb9dadc511f9560a), `akrherz`, November 7, 2024 | `mltbtm.for`: after `locate`, changes negative `flyern` to 1 and caps `layern` above 9 at 9 | A frozen-soil workaround affecting execution/model indexing; not merely formatting. Commit reports an upstream issue, not an upstream fix or merge |

DEP's earlier [`6a0e5ea0`](https://github.com/dailyerosion/dep/commit/6a0e5ea0fe3e77cc32ae2685b84b5c3bc524ee79) (September 14, 2021) changes a `stmtim.for` climate-version branch from `vercli .ne. 0` to `vercli .lt. 0` to select dew-point handling. The added comment uses `DEH`, but the patch's author identity and repository context distinguish it from legacy David Hall contributions. Initials alone are not attribution evidence. This earlier patch is not part of the nine-file count for the newer 2024 source directory.

## WQ has a verifiable additional fork and integration stage

Git establishes that McGehee repository HEAD `d9f5097` is an ancestor of the Forest-consumed chemistry pin `3a0b175`; their merge base is exactly `d9f5097`. The intervening derivative commits inspected here are by **Roger Lew, December 4–6, 2026**. Thus, the lineage contains three distinguishable artifacts:

1. McGehee's published WQ source distribution and executable package.
2. Roger Lew's WQ chemistry derivative, carrying additional numerical and output corrections.
3. The Forest host, which applies further coupling patches and links the chemistry into Forest executables.

At the consumed chemistry pin, the delta from McGehee HEAD affects **five `SRC` files** (56 inserted and 13 deleted lines), plus decision documents and tests. The source changes address profile/soil-pool handling, phosphorus precision and depletion, stable organic nitrogen and ammonium reaction partitioning, and large residue output. These are code-diff observations; this audit does not rerun the accompanying validation. [Pinned derivative comparison](https://github.com/rogerlew/WEPP-WQ/compare/d9f50977140e1f66618529a193024da3014ca085...3a0b1752d2a573333e77fb1235633625258124ff).

Forest's [`build_wepp_wq_library.sh`](https://github.com/wepp-in-the-woods/wepp-forest/blob/2257e5aab/tools/build_wepp_wq_library.sh) archives `SRC` at that exact pin, applies `forest-coupling.patch`, `management-schedule.patch`, and `numeric-readers.patch`, and compiles the patched chemistry with Forest state/budget support. [`build_wepp_wq_pair.sh`](https://github.com/wepp-in-the-woods/wepp-forest/blob/2257e5aab/tools/build_wepp_wq_pair.sh) builds both Forest executables. This is direct build-contract evidence of integration, stronger than a shared repository name or publication citation.

Both inspected WQ repositories contain an AGPLv3 `LICENSE` file. McGehee's README separately describes limits on redistributing original WEPP source and the partial nature of the public package. Record both facts; the presence of the license file does not fill missing source or establish licensing terms for excluded code. [McGehee software](references.md#mcgehee-software-2026), [WQ derivative](references.md#wq-derivative-2026).

The upstream WQ repository's inspected latest commit is an October 11, 2025 README change. The derivative has December 2026 source changes. These observations distinguish activity in the two repositories; they do not establish formal abandonment of upstream WQ or identify funding for the derivative work.
