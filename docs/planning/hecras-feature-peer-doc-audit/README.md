# HEC-RAS feature, publication and documentation audits

Evidence reviewed through December 22, 2026. Classic HEC-RAS covers the 1993 public test through [7.0.2](https://www.hec.usace.army.mil/confluence/rasdocs/rasrn/7.0.2/new-features). HEC-RAS 2025 is a separate development line.

| Question | Read | CSV tables |
|---|---|---|
| What changed and who published on each capability? | [Release history, feature chronology and article register](Release-history.md) | [Releases](data/releases.csv) · [Features](data/features.csv) · [Evidence](data/evidence.csv) |
| Which features have detailed guidance and what can be checked? | [Documentation audit and feature checks](Documentation-audit.md) | [Feature checks](data/documentation-features.csv) · [Findings](data/documentation-findings.csv) |

Of 262 classic families, **80** have a journal description, **13** more have only a mention, **223** have substantive current guidance and **74** have both substantive guidance and a journal description. Only **seven** have direct evidence from both developers and users. Of 88 journal papers, **three** clearly span distinct physical settings and **one** clearly documents separate calibration across them.

Treat these as counts in the reviewed material. The article search was selective. Journal metadata was used as a proxy for peer review. No implementation inspection or independent model runs were performed. Current documentation was assessed against published evidence. The two reports explain threshold choices, changing version labels, early release uncertainties, and the distinction between a public test result and broader accuracy.

## How to use the evidence

1. Filter features to Science, Operations or Preview. Use the release key to read the change record. Dating distinguishes version-specific changes from grouping and upper bounds.
2. Join feature ID to the evidence and documentation tables. Join evidence paper to paper key and study-site key. The H and S prefixes identify discovery lists. IDs are local to this edition.
3. Filter depth to Described or Named for priority. Lead and Coauthor require development credit. The `both_roles` field reports the earliest side only where both have direct evidence. Blank fields indicate no qualifying record. Open and Related stay visible for follow-up.
4. Check the study setting and calibration text before interpreting a site count. Compare the version used in the paper with the release reference. Explore the comparison link in each documentation row to see the scope of corroboration.
5. To reproduce the headline counts, run `python3 verify.py` from this directory. The check uses the CSV records and the Python standard library. It checks counts and joins without redoing the literature review.

## Supporting files

| CSV | Rows | Contents |
|---|---|---|
| [summary](data/summary.csv) | 9 | Scope and domain counts for both audits. Rows overlap. |
| [releases](data/releases.csv) | 68 | Dated release and preview records, changes and source caveats. |
| [release-sources](data/release-sources.csv) | 103 | Source inventory with available digests. Release keys can be shared. |
| [release-packages](data/release-packages.csv) | 41 | Published package metadata. Asset dates can differ from release dates. |
| [features](data/features.csv) | 271 | Chronology, strongest evidence, first publication by role and depth, and site flags. |
| [evidence](data/evidence.csv) | 244 | One feature and journal article per row, with rationale, credit and access notes. |
| [papers](data/papers.csv) | 88 | Article register with DOI, byline, access level, site and alternate publication dates. |
| [study-sites](data/study-sites.csv) | 88 | Setting and calibration evidence for each article. The feature list includes descriptions only. |
| [external-context](data/external-context.csv) | 5 | External methods excluded from native feature counts. |
| [documentation-features](data/documentation-features.csv) | 271 | One check per family with linked manual, comparison and journal matches. |
| [documentation-findings](data/documentation-findings.csv) | 271 | One comparison category and finding per family. |
| [documentation-pages](data/documentation-pages.csv) | 734 | Selected web sources, section titles, collection labels and SHA-256 digests. |
| [reference-documents](data/reference-documents.csv) | 16 | Selected PDF locations and SHA-256 digests. |

See the [hydraulics search notes](data/hydraulics-search.txt) and [sediment and other topics search notes](data/sediment-search.txt) for search terms and selection limits. The [consistency check](verify.py) covers both audits. This directory contains original summaries and evidence tables, public source links and available hashes. Publisher articles, external manuals and executable packages remain at their cited locations.
