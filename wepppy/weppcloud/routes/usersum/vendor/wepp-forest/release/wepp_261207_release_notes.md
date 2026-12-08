# WEPP 261207 for Linux

Select `wepp_261207` for hillslope and watershed simulations, including those using breakpoint climate. On days when one channel received snowmelt and another received rain, the watershed model could reuse the melt profile for the rain channel. This could produce a zero-duration interval and stop the simulation. Each rain channel now receives the observed storm times and intensities. The repaired source completed the original nine-year, 632-hillslope case. [Repair and validation](https://github.com/wepp-in-the-woods/wepp-forest/blob/cb4984d8a0d6fcf962e8d97efb3b36ca9886bc2a/docs/work-packages/20261207_watershed_breakpoint_profile_repair/tracker.md)

This dated release uses the exact Linux watershed and hillslope binaries from beta 5 revision 6, including its tile-drain fixes. Both 261207 JSON sidecars declare `wq_supported: false`. For water-quality runs select `wepp_261204_wqbeta5`. The pair supports Gregorian HBP passes and up to 23 input soil horizons. Regenerate hillslope passes and route the watershed with the matched pair when moving from an older release. [Source pair and earlier revisions](wepp_261204_wqbeta5_release_notes.md#revision-6)

| Executable | SHA-256 |
| --- | --- |
| `wepp_261207` | `322c0cdf00605a8e1b60d75d723f46a9962d5a63059194d36075f3368a44b6d7` |
| `wepp_261207_hill` | `3679bc0e6b9d33338d1e6f7ca3cc6799e6f3c4f41692b4c922874fda961e2ef7` |
