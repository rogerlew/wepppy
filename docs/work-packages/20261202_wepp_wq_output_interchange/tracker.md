# WEPP-WQ output interchange tracker

Queued on 2026-12-03 UTC at the user's request during the Palouse timing review. The release candidate still exposes daily chemistry as native text.

| Milestone | Status | Acceptance evidence |
| --- | --- | --- |
| Freeze schema and source contracts | Open | Native column/units and row-layout inventory, supported release matrix, compatibility plan |
| Implement native decoding | Open | Committed fixtures, malformed inputs, multi-OFE and mixed layer tests, raw-to-Parquet comparisons |
| Wire finalization and catalog | Open | Generated parent and Omni outputs, retry and stale-output controls |
| Qualify scientific use | Open | Date-keyed treatment comparison, unit-aware aggregation, measured runtime and memory |

The owner is the WEPPpy interchange maintainer, coordinating the native reader with wepppyo3. [Package brief](package.md)
