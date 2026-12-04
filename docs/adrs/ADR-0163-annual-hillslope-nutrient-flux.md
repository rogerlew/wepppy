# ADR-0163: Display annual nutrient flux per modeled hillslope hectare

Status: Accepted

Date: 2026-12-03

## Decision and rationale

GL Dashboard reports six transport measures for each complete physical calendar year, in kg N/ha or kg P/ha. Select one surface or bottom layer per OFE per day. Combine mineral and organic sediment P before aggregation. Multiply each OFE's annual flux per hectare by its modeled area and divide the summed mass by total modeled hillslope area. The implementation can use square meters in both numerator and denominator because the area conversion cancels. Equal-area OFEs each contribute once. Comparing scenarios uses the same year and the intersection of hillslopes with valid values.

An unweighted OFE average gives unequal-area OFEs equal influence. Summing all layer crossings overstates transport below the profile. Soil stocks require a different temporal summary. These are hillslope results and do not imply delivery to the outlet.

## Decision provenance

The WEPPpy operator and Codex agreed on the six pathways and annual comparison during the 2026-12-03 Pacific dashboard specification session. The operator approved the reporting definition. Codex implemented it. Previously these fields were available from the daily chemistry output.

## Evidence and recovery

The retained 2009 wheat–lentil pair and 2000 three-OFE example provide independent checks. Withdraw the display if map or comparison values diverge from native fluxes. Existing native and Parquet results remain readable. [Measure contract](../ui-docs/contracts/gl-dashboard-wepp-wq.md) · [Validation tracker](../work-packages/20261203_wepp_wq_dashboard/tracker.md)

## All Years reporting

On 2026-12-03 Pacific the operator requested All Years as the default with the existing WEPP statistics. Codex implemented the display convention. For each hillslope, use the common complete calendar years and apply mean, discrete P90, sample standard deviation, or 100 times sample standard deviation divided by mean to its annual fluxes. Undefined variability and incomplete hillslope histories have no value. Compare the two independently summarized hillslopes in difference mode. CV differences use percentage points. The previous default displayed the latest annual flux. Individual years remain selectable.
