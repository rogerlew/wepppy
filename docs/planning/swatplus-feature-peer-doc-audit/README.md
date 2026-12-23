# SWAT+ release, peer review and documentation audits

This directory preserves the 22 December 2026 audit snapshot. The release and documentation audits share an inventory of 208 feature families. Of the 173 scientific families, 60 had a substantive journal description in the material reviewed, 150 had a substantive manual claim consistent with the checked source, and 52 met both criteria.

## Reports and CSV tables

- [Release history and peer review](Release-history.md) traces releases back to the pre-GitHub archives. The [feature inventory](data/features.csv) lists publication priority. The [evidence table](data/evidence.csv) pairs each paper with the feature it covers, the depth of coverage, developer credit and calibration design.
- [Publication delay report](Publication-delays.md) compares the first recorded milestone for each scientific feature family with its earliest identified substantive journal description. It separates the original 58 families from the 115 later additions and reports coverage at one to ten years.
- [Documentation audit](Documentation-audit.md) compares the [62.0.1 manual](https://docs.swat.tamu.edu/62.0.1/) with the [matching source](https://github.com/swat-model/swatplus/tree/6f515368525e7d84089ae0f9d33f4c9115de5679/src). The [documentation checks](data/documentation-features.csv) link each finding to manual sections and code where available.

The literature counts reflect the papers and portions of articles examined. The documentation audit checks selected claims against source code. It does not establish that all behavior in a feature family is correct or that the feature has been validated in simulations.

## Supporting tables

Treat revisions, dates and IDs as text when importing the CSV files. URL columns preserve section anchors and source line numbers. See the [publication and authorship key](Release-history.md#2-feature-history-and-publication-priority) and [documentation counts](Documentation-audit.md#scope-and-counts) for definitions and totals.

| Table | Rows | Contents |
| --- | ---: | --- |
| [Releases](data/releases.csv) | 83 | Release and revision records with change summaries and sources |
| [Features](data/features.csv) | 208 | Earliest release evidence, journal coverage and publication priority |
| [Publication delays](data/publication-delays.csv) | 173 | Scientific feature families, recorded milestones, first publication dates, delay bounds and five-year outcomes |
| [Evidence](data/evidence.csv) | 260 | Individual feature and paper associations, including related work |
| [Papers](data/papers.csv) | 65 | Bibliographic records, DOIs and attribution evidence |
| [Study sites](data/study-sites.csv) | 65 | Study settings, contrasts and calibration design |
| [Archive](data/archive.csv) | 96 | Historical records and commit links |
| [Source files](data/source-files.csv) | 982 | File paths and source revisions |
| [Documentation features](data/documentation-features.csv) | 208 | Source checks and documentation classifications |
| [Documentation findings](data/documentation-findings.csv) | 17 | Conflicts, unresolved checks and partial coverage |
| [Documentation pages](data/documentation-pages.csv) | 112 | Indexed pages, URLs and SHA-256 hashes of the retrieved HTML |

Join **Feature ID** in the features and evidence tables to **ID** in the documentation tables. Use **Paper** in the evidence and study site tables to look up **ID** in the paper register. P30 identifies the 60.5.5 build only and has no feature association.

The underlying articles, source repositories and manual pages remain with their publishers.
