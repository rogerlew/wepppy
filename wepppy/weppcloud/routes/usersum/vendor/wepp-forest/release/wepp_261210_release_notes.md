# WEPP 261210 for Linux

## Executive summary

Use the dated Linux release for hydrology and erosion. It includes programs for an individual hillslope and for a watershed assembled from hillslopes. The companion beta uses copies of the same executables with water quality enabled in its accompanying JSON files.

## Highlights

WEPP now uses the infiltration rate from the last wet interval when calculating how much water soaks into a channel bed as flow recedes. In one frozen-soil test event, correcting the interval and the solver precision brought modeled channel loss from 1.63 to 0.01 cubic meters, in agreement with an independent calculation.

Water can also reach a channel after rain has stopped. The hillslope program now records that return flow and its timing separately from rainfall runoff in the binary file passed to the watershed program. Previously the watershed could read the total as storm runoff on a day with no storm duration and stop.

[Scientific release notes (PDF)](/weppcloud/static/reports/wepp/release-notes/wepp_261210_wqbeta6/wepp_261210_wqbeta6_release-notes-r1.0.pdf) · [Companion water-quality beta](wepp_261210_wqbeta6_release_notes.md)

## Validation

All 1,946 software regression tests passed. The hydrology pair ran the 34 standard hillslope cases, and 238 output files matched the reference calculations byte for byte. The watershed and reporting tests recovered all 3,288 days in a delayed-return-flow case and all 1,095 days in a mixed-runoff case.

## Legacy parity and rollback

Regenerate hillslope pass files before running an affected watershed. A new reader cannot recover the timing of return flow from a file that contains only the total. Binary passes that carry the runoff sources and timing use version 2.1. Files that do not need those fields can still use 2.0. To reproduce a beta 5 or dated 261207 run, keep its executable pair, JSON files and original model inputs together.

## Operational guidance

Distribute each executable with the JSON file of the same name. Run the hillslopes first, then route their outputs with the matching watershed executable. For reports that read the new binary pass format, use the compatible reader in wepppyo3 commit f0677d5a8e283337f14ddcee7d7e2129559afe1b. Nutrient results in this release describe hillslopes. The watershed step routes water and sediment.

## Provenance and references

Built from Forest `3ac8e81ff53378a364ec7f3ea62eea3f53829688` with `/usr/bin/gfortran` and the pinned WEPP-WQ revision `f2a99bf7906db066763f27a8f0bbb65ce84750c3`.

| Executable | SHA-256 |
| --- | --- |
| `wepp_261210` | `9ff0f7b24adc62894299a27f892680a4d26b8e45ef8010f01f91461393626dab` |
| `wepp_261210_hill` | `cee7ec692fd4b56a84959326d4c190a6da609ff11050f908a60fbbbaf6268eda` |
