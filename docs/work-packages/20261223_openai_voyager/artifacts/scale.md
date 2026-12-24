# How large was the effort?

The most consequential number is **one primary human maintainer** in the [operating standard](https://github.com/rogerlew/wepppy/blob/cfa40f838e9cf70d723dc68b3e06d9c8e24dc1b6/AI_AUTHORITY_OPERATING_PRACTICES.md#L1-L42). A large engineering footprint creates a succession problem. A stranger's ability to reconstruct a failed experiment is a more useful test of leverage than raw output.

## Public profile and annual trends

On December 24, 2026 UTC the [public GitHub profile API](https://api.github.com/users/rogerlew) reported 142 public repositories, 30 public gists and 25 followers. The account opened in 2013. The [calendar](https://github.com/rogerlew) is dynamic. We read anonymous day cells from January 1 through December 23 **in every year**, UTC. The [full series](profile.csv) begins in 2014, the first full calendar year after opening. Run `python3 profile.py` to repeat the query. [GitHub's attribution rules](https://docs.github.com/en/account-and-profile/concepts/contributions-on-your-profile) cover several kinds of activity and can change past counts as visibility or attribution changes.

| Year through Dec 23 | Contributions | Active dates | Q1 | Q2 | Q3 | Oct 1–Dec 23 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2020 | 1,757 | 161 | 167 | 176 | 331 | 1,083 |
| 2021 | 931 | 143 | 290 | 251 | 187 | 203 |
| 2022 | 1,126 | 165 | 336 | 412 | 257 | 121 |
| 2023 | 994 | 158 | 288 | 170 | 216 | 320 |
| 2024 | 1,600 | 220 | 498 | 733 | 139 | 230 |
| 2025 | 4,229 | 287 | 420 | 707 | 1,370 | 1,732 |
| 2026 | 10,663 | 332 | 1,320 | 2,000 | 3,339 | 4,004 |

Through matching dates, 2026 was 2.52 times 2025. Activity per active date rose from 14.7 to 32.1. The rise began before the December Rust effort. The data cannot separate model advances from time invested, changes in task mix, automation or repository coverage.

**A second view.** The [WEPPpy monthly work log](https://github.com/rogerlew/wepppy/blob/cfa40f838e9cf70d723dc68b3e06d9c8e24dc1b6/docs-monthly-work-log.md#L847-L874) reconstructs October 2025–September 2026 from Git. Its monthly entries sum to 7,900 non-merge commits across the covered repositories. The six-repository July–September table sums to 3,158, of which 2,254 were in openWEPP and 811 in WEPPpy. Much of the effort went into the approach that stalled. These are repository totals across authors. Raw additions include evidence files and binaries.

At WEPP-Forest revision `46a71e61447d2da7e3290ef2eb051d0a99aeaf71`, `git log --no-merges 46a71e61447d2da7e3290ef2eb051d0a99aeaf71 --format=%aN | sort | uniq -c` yielded 842 non-merge commits under Roger Lew. The first reachable commit dates to December 9. The pinned head dates to December 23. This records author metadata across an unusually concentrated period of work. It cannot establish who wrote each line. The [credit record](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/46a71e61447d2da7e3290ef2eb051d0a99aeaf71/docs/attribution.md#L27-L119) is indispensable.

## Full stack source census

At the [17 local Git revisions](loc.csv), the five core repositories contain **515,036** counted source lines plus **383,768** in tests and tools. Including deployment code and the two supporting forks gives **1,184,635** lines. Including related experimental, legacy and companion repositories gives **1,825,585** across the wider inventory. These measurements include inherited and potentially repeated code. They do not measure individual authorship, unique functionality or the size of a running deployment.

| Inventory | Source | Tests and tools | Total |
| --- | ---: | ---: | ---: |
| WEPPpy | 393,949 | 334,499 | 728,448 |
| wepp-forest-rs | 46,982 | 17,038 | 64,020 |
| cligen-rs | 23,495 | 27,504 | 50,999 |
| wepppyo3 | 44,118 | 3,657 | 47,775 |
| Peridot | 6,492 | 1,070 | 7,562 |
| open-wepp-org and weppcloud-deployments | 1,434 | 696 | 2,130 |
| weppcloud-wbt and Rosetta | 279,282 | 4,419 | 283,701 |
| openWEPP, Forest Fortran, WEPP-WQ, SWAT+, jimf-cligen532 | 305,891 | 139,787 | 445,678 |
| Culvert_web_app, fswepp-docker and fswepp2 | 179,601 | 15,671 | 195,272 |
| **All 17** | **1,281,244** | **544,341** | **1,825,585** |

Run `python3 loc.py PARENT wepppy wepp-forest-rs cligen-rs` on named local clones or omit the repository names to count all available pinned clones together. Private revisions require authorized copies. [The counting code](loc.py) extracts selected tracked file types at fixed revisions and uses cloc 1.98. It excludes comments, blanks, documentation trees, HTML, YAML, data, examples, common vendor, build and generated paths, binaries, files over 2 MB and several known bundled libraries. It retains duplicated files in counted paths. Line attribution is path-based. Embedded Rust tests, generated code, upstream libraries and tests with unusual names may remain in source. Configuration-heavy deployment work is underrepresented. The first exploratory count included archived web pages. We removed HTML throughout before freezing these numbers.

## What computation actually ran?

In the [published scale replay](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/46a71e61447d2da7e3290ef2eb051d0a99aeaf71/docs/work-packages/20261214_watershed_scale/package.md#L50-L128), routing the same 1,349 hillslope histories over 21 years took 921.13 seconds in a serial parent and 121.11 seconds on 16 workers. Code, parallelism and cache conditions differ. A second one-year load test routed 50,000 copies derived from one history through 25,000 reaches. These are computational loads. They provide no census of distinct observed watersheds or external users.
