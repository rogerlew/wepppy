# Publication review for TB-20261215-HOURLY

Revision 0.2 is a review draft dated 15 December 2026. The byline follows
the series defaults. Scientific review and publication approval are pending.
The draft remains outside the public reports tree.

## Author checks

- [x] Run three complete synthetic histories, read each paired pass, compare
  water-based allocation with sediment-based allocation and check day 4 mass
  and volume independently. Preserve the channel water residual warning.
- [x] Repeat from an independent build. The original four CSVs matched
  byte for byte. The executable hashes differed. Both binaries contain
  directory-specific build paths. The manifest records both identities.
- [x] Check the older peak estimator, single and multiple OFE comparisons,
  and separate winter fix against the retained studies.
- [x] Compare the daily and hourly model runs and the matched-volume and
  peak control. Verify 144 endpoints per run plus the opening flow, daily
  volumes, peak times and the two-hour integrals.
- [x] Exercise daily HBP 2.0, SRC3 2.1 and paired 2.1 with the WEPPpy-pinned
  wepppyo3 release. Test daily columns, ordinary and AgFields Parquet and
  single-source AgFields weighted combination. Confirm explicit refusal on
  paired weighted input. This test covers one example and one native build.
- [x] Compile twice with shell escape disabled. Inspect all six pages, all
  six plots, text extraction, page bounds, PDF links, fonts and numeric anchors.
  The [verifier](verify.py) checks link destinations against local model objects
  and the specified external source list. Access to project links can vary.
  No embedded files, JavaScript, raw legacy source or internal paths in the PDF.

## Before release

- [ ] Have a hydrologist review the event assumptions and the handling of
  large multi-element responses. Recheck the channel water residuals, limits
  of hourly inference and the hydrograph comparison.
- [ ] Confirm the release executable, run-file contract, HBP producers, deployed
  reader and available WEPPcloud reporting options. Verify compatibility on a
  deployed project.
- [ ] Confirm authorship, AI disclosure, recipient access to references and
  accessibility requirements. Obtain document-specific approval from Roger Lew.
- [ ] Follow the [series publication procedure](../README.md) to freeze a release
  PDF, hash and manifest. Verify any published download separately.
