# WEPP-Forest through the April 30, 2026 reissue

[Release history and feature chronology](Release-history.md) · [Documentation audit](Documentation-audit.md) · [Data tables](data/) · [Summary CSV](data/summary.csv)

**90 of 175 feature families (51.4%)** have a journal description in the reviewed material. Another **15** appear by name only. The strongest evidence is concentrated in inherited WEPP science. A stricter read finds **64** families with an explanation of how the process or operational rule works. **59** have a description linked to an article whose text was checked beyond the abstract or an indexed excerpt. These filters overlap.

| Scope | Families | Described | Named only | Mechanism | Matched documentation | Documentation conflict |
| --- | --- | --- | --- | --- | --- | --- |
| All | 175 | 90 | 15 | 64 | 135 | 5 |
| Science and model behavior | 151 | 84 | 15 | 59 | 121 | 3 |
| Operations and reports | 24 | 6 | 0 | 5 | 14 | 2 |
| Present by the May 2020 import | 155 | 90 | 15 | 64 | 127 | 1 |
| Later Forest milestones | 20 | 0 | 0 | 0 | 8 | 4 |

The last two rows regroup the same features by date. The 20 later families include 11 operational capabilities and nine modeling capabilities or inputs. Two have related studies. A parameter study of burned ground alone cannot establish review of the 9002 saturation equation.

**How much was specific to this code?** Of 72 journal articles retained, 71 have a direct match. Only [Dahal et al.](https://doi.org/10.13031/ja.15623) explicitly match the shared [2020.5 version label](https://github.com/wepp-in-the-woods/wepp-forest/blob/dac3c950d8b16cc73774bf5ce2e7e11f80baac70/src/inidat.for#L336) in this sample. They describe 14 feature families. None identifies the exact April executable. This audit measures *coverage of capabilities in the literature*. A journal article can use a capability without reviewing its implementation, checking numerical accuracy or independently validating it.

**What stands out** is the difference between the documentation available for a user and the evidence for transfer to another environment. In 79 families both a matching documentation claim and a journal description were found. For another 56 the claim agreed but there was no journal description. Only 29 families have a description in a study with demonstrably contrasting settings. Two features have clear evidence of separate fitting in both environments. Those fits used different response variables. The gap for recent work is less surprising given publication lag and the number of operational changes.

## What counts as a feature

The [SWAT+ audit](https://github.com/rogerlew/wepppy/blob/master/docs/planning/swatplus-feature-peer-doc-audit/Release-history.md) separates science and operational capabilities and tracks research antecedents. The [HEC-RAS audit](../hecras-feature-peer-doc-audit/Release-history.md) groups controls for a single capability and separates alternatives with distinct equations, assumptions or workflows. This audit adopts both principles.

Count a family when a user can select a distinct input or workflow, obtain a separately interpretable output, or test a process or decision rule against a distinct expected result. A process can count even if always active. Apply these tests once per capability in the pinned tree.

- Split the two Muskingum-Cunge methods because coefficient updates differ. Separate pond outlet types that have different discharge relations. Group the three snow calibration values because they share one configuration workflow.
- Group implementations across time steps unless a separate mode changes the calculation or what a user can choose. A general input and a version-specific law can both count if they have different testable behavior. Their publication matches require separate support.
- A higher supported scale or a new output counts if it enables a distinct workflow. Guard clauses, small limit increments, formatting, aliases, compilers, precision ports and repeat packages stay in the changelog. A fix to a method does not start a second family.
- Exclude external weather generation, GIS delineation, web controls without an engine counterpart and separate WEPP-WQ development. The [snow drift call](https://github.com/wepp-in-the-woods/wepp-forest/blob/dac3c950d8b16cc73774bf5ce2e7e11f80baac70/src/winter.for#L315) is commented out. Presence of a routine, research prototype or planned contract alone is insufficient.

## Boundaries and reproducibility

The cutoff applies to both software and publication dates. The [April reissue](https://github.com/wepp-in-the-woods/wepp-forest/tree/dac3c950d8b16cc73774bf5ce2e7e11f80baac70) resolves the ambiguous label `wepp_260430`. The [first issue](https://github.com/wepp-in-the-woods/wepp-forest/commit/200291072eb9d2dad86739c9aee284688f28ae6d) had a truncated leap-day assignment. Both appear in the history. No later builds enter the inventory. The source repository and its local changes were left untouched.

The release evidence covers 264 reachable commits and 101 package events. The source inventory records 238 Fortran files, 246 include files and the makefile at the pin. Primary feature anchors are entry points into the code. Blank anchors in the file inventory include supporting routines and files outside the selected families. The [import crosswalk](data/import-anchors.csv) checks a matching line or earlier variant for each inherited family. Matching a line supports dating, with no inference of identical behavior elsewhere. Some dated releases came from dirty builds, so a commit link may identify the archive rather than the exact compiled inputs.

The searches were retrospective. Journal article metadata and DOIs were checked against Crossref. Journal status serves as a proxy for peer review. Referee reports were unavailable. Selection, attribution and claim matching are judgment calls. Results give evidence found in this search, without a confidence interval or claim of complete historical priority. Do not rank models by these percentages. Their source visibility, denominators and literature access differ.

## File guide

| Question | Evidence |
| --- | --- |
| Which releases and rebuilds can be verified? | [Milestones](data/releases.csv), [all reachable commits](data/history.csv), [package hashes](data/release-packages.csv), [dating method](data/release-methods.txt) |
| Which behavior changed, and where? | [Features](data/features.csv), [source inventory](data/source-files.csv), [2020 anchors](data/import-anchors.csv) |
| Who published, and what did the paper say? | [Feature–paper evidence and development credits](data/evidence.csv), [journal articles](data/papers.csv), [sites and fitting](data/study-sites.csv) |
| How was literature located? | [Hydrology search](data/search-water.txt), [erosion and management search](data/search-sed.txt), [adjudication notes](data/review-notes.txt) |
| How current are the guides? | [Claim checks](data/documentation-features.csv), [corrections](data/documentation-findings.csv), [document fingerprints](data/references.csv) |
| Can the results be checked offline? | Run `python3 verify.py` here. The optional `--repo /workdir/wepp-forest` also checks source and archive data against Git. |

The files are UTF-8 CSV, Markdown, plain text and a standard-library Python verifier. Join on `feature_id`, on `paper` to the paper register's `key`, and on `release_key` to the release register's `key`. ID lists use spaces. Retain identifier and partial date columns as text. Paper IDs beginning H or S reflect the search stream. A second ID in `also` refers to the same DOI. The evidence file contains one row per paper and feature, with the original search IDs retained. See [verification notes](data/verification.txt) for the build checks.
