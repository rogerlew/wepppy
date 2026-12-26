# Review of gridMET daily temperature ordering

2026-12-26 UTC. An independent Codex correctness reviewer checked the
production patch and tests on fix/gridmet-temperature-ordering against
00d3f8760. The [contract decision](20261226_contract_decision.md)
and two reviews preceded implementation in ancestor 3f06615f2.
[CLIGEN-01, gridMET temperature ordering](../../../schemas/cligen-executable-selection-contract.md#gridmet-temperature-ordering)
defines the result. No security boundary changed.

## User outcome and scope

Observed gridMET should produce usable climate files when both extrema
are present but reversed. Independent interpolation of two ordered grids
can reverse a pair. The source can also supply a negative range. Rounding
can hide either problem. Generic grid interpolation operates on one field
at a time. WEPPpy first owns the pair and the choice of derived output.

| Input or consumer | Required result and evidence |
| --- | --- |
| Point acquisition and interpolated series | Preserve both original temperatures in Parquet. Rebuild forcing from the reported values. Read back all 366 days in test_gridmet_precision. |
| Jimf and Rust PRN | Both routes use corrected °C before rounding. Verify equal output extrema for a negative crossing, humidity, original Tmin floor, wind and radiation. |
| Rust mapped | Retain original RH and dew point. Read full precision corrected staging, v2 and generated text. Never switch to PRN on failure. |
| DEP NEXRAD | The direct writer bypasses generation. Read back 2/4 °C as 3/3 °C with a 4 °C dew point floor. |
| SNOTEL, precipitation-only, wind-only | These paths do not replace both temperatures from gridMET. Existing supplementary behavior remains. |
| Ordered or equal | Preserve values and avoid reporting a correction. Tests include equality and previously valid days alongside crossings. |
| Absent, empty or incomplete | Acquisition failures and empty mapped intervals keep their existing errors. PRN retains a missing suffix and rejects interpolated internal holes. Mapped coverage must still span complete years. |
| Legacy or failed build | No edits on load. Prior output remains subject to existing publication rules. Rebuild to regenerate. Original Tmin remains the historical dew point bound. |
| Other datasets and PRISM | No general climate input repair. PRISM continues to reject invalid source pairs and handles its own introduced crossings. |

The reviewer found no blocking production issues. They recommended a
larger dry inversion to distinguish original and repaired Tmin after
text rounding. The test adds 2/4 °C and checks for 4 °C on each PRN route.
With the previous implementation eight cases failed across all six
generator combinations, the DEP writer and the partial-year test.

## Generated and consumed files

Run [replay_gridmet.py](replay_gridmet.py) explicitly under isolated
pytest on Forest with access to the three archives. Writes use private
temporary directories. Receipt `5dadd1b67d7a49b5b3c8184b1d1c04c0` passed
all three replays with UID 1000 and GID 993. The first probe bypassed
the process pool and passed noncontiguous arrays. The successful probe
uses the real interpolation worker and the 25-column water format of
the archived project binary.

- soft-boiled-copying used archived point Parquet and station parameters.
  One PRN row changed in 9,131 days. On 2010-12-28 Jimf now emits
  −0.6/−0.6 °C. Native PRISM revision with the archived tiles accepted
  every day and returned 1.1/0.0 °C on hillslope 1 for that date.
- misty-eyed-divorcee used all eight 2002 NetCDF variables at TOPAZ 132.
  CLIGEN-RS 6.0.0 accepted day 313. Both staged extrema and both v2
  extrema equal 5.482278766559859 °C. The text gives 5.5/5.5 °C.
  The other 364 daily pairs match the interpolated values exactly in v2.
- mdobre-undimmed-cellulite used all 2008–2024 NetCDF variables at
  TOPAZ 11751. Restrict the preparation service to hillslope 2785 and
  use the original climate map. The generated and prepared files match
  byte for byte. On 2023-08-30 the pair changed from 13.3/13.9 to
  13.9/13.9 °C. All other days retained both temperatures. WEPP completed
  with the archived run, slope, soil and management inputs. All 6,210
  daily water rows were finite and matched calendar and precipitation
  within 0.011 mm.

| Artifact | SHA-256 |
| --- | --- |
| Installed wepppyo3 climate extension | `45e8071962a54e11cfdd397c129fb4830964da69335bc313de24a1fca43d8212` |
| Regenerated point wepp.cli | `325e46aa53b9d2d6116cb54e04ee78c51cfc12287236adb65ae9ecf4cd52f396` |
| Regenerated mapped 2002 text | `525a8b6aae3f90901c72af351d7b5b5d576aafe94e408e36fd2000ac13ad09e9` |
| Archived p2785.cli | `2fad2e2b37e920b8bbd269589bca534aea6b64bf3370cdb966965996e1764bdd` |
| Regenerated p2785.cli | `8336ea0005ee0c36b8420b724152281489450e23fbf117b7c02bbdf8438e885e` |
| wepp_260803_hill | `86ef065c8d8c6c1e644db40c022c7c850701c0c174d3c622dfa28f1d6da122e7` |
| Regenerated H2785.wat.dat | `8c60cf8bc0d6b118a328b5cd514c74216214f41242feca9e3b4955384479155d` |

A separate read-only check covered all 358 affected interpolated files
from the nine-project scan. For each file, copy the frame, call
`ordered_forcing`, compare the source with the copy and compare all
unaffected rows and other columns exactly. Check each replacement against
the decimal midpoint to 1e-12 °C. Across 2,203,782 rows, all 358 pairs
were repaired with zero remaining inversions. Only the three archive
cases above were replayed through generators. No live acquisition,
production deployment or rewrite of existing results was performed.
