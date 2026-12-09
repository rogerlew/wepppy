# Correctness and user-experience review

## Creation and access

The existing Internal Palouse Agriculture card carries one optional checkbox. The same named preset, group membership and acknowledgment govern both creation modes with either project writer. Unknown overrides remain subject to the preset allowlist. Landuse selects the established grass entry. Subcatchments controls geometry. No new scenario inputs or external services are required.

## Assignment and input compatibility

The single-OFE writer retains the original manifest and schedule names. The Palouse source-footprint digest excludes the new buffer catalog entry so existing project snapshots remain usable. Multi-OFE classification repeats the hillslope assignment before applying management to the eligible terminal segment. A headwater retains its hillslope management along the entire profile. A short side hillslope can be entirely grass. Soil preparation applies crop tillage conductivity only on the cropped segments. Parent and child outputs have matching segment geometry. A child file write leaves the parent’s management intact.

The initial replay exposed an upside-down length assignment in the generic segmentation path. Palouse now places the requested buffer length at the end using the native explicit breakpoint writer. The private project replay checked the actual slope files. Mismatched soil and chemistry element shapes stop preparation. A zero or nonfinite enabled buffer length is invalid.

## Executed evidence

The native harness checks both nutrient ledgers for missing or duplicate dates, both tested fertilizer rates, the exact elemental N doses at the expected dates, three positive harvests in crop order, terminal grass with zero purchased N, native output geometry, report area fractions and N/P closure. A separate private parent and Omni child replay checks the inherited slopes, the staged management, and execution on a five-element hillslope over 39 years. [Cases, results and reproduction](verification.md)

Hydrology and chemistry use the modeled hillslope area, while crop expenditure uses cropped area. The report verifies uniform crop schedules and management and the grass toe’s perennial identity and zero-operation schedule before attributing costs. The examples qualify execution and nutrient accounting. They do not calibrate runoff reduction against field observations.
