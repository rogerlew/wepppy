# WEPP-WQ beta 4 for Linux

Use this matched hillslope and watershed pair for the experimental Palouse Agriculture interface. Beta 3 consumed common-year binary padding as a physical day during multi-year watershed routing. In the six-year trial, the error first appeared January 1, 2010. It changed daily channel inflows and could change outlet sediment totals. Hillslope N/P harvests are computed independently of the watershed reader.

Beta 4 uses the Gregorian physical date and labels its hillslope passes `wepp-gregorian-v1`. The paired wepppyo3 converter verifies stored records and omits synthetic day 366 in a common year. Attempting to route a legacy calendar pass fails with a request to regenerate the hillslopes. A previously saved project must select beta 4 and rerun its parent, Agriculture scenarios and reports.

The executable source is Forest default revision `eb48e97e199ccaebed7b342fdf3e1684c648ca41`; the pinned WEPP-WQ chemistry revision is `d9f50977140e1f66618529a193024da3014ca085`. The physical hydrology baseline is the Forest default source line. Differences between beta 3 and beta 4 can include changes from that source line as well as the routing repair. The Linux CPython 3.12 WEPP interchange artifact is in wepppyo3 default revision `4b2828d4649bcbb048f167384ffbeff6e19b1e39`. Raw daily chemistry remains a hillslope product.

## Evidence

Two- and three-hillslope fixtures preserve the contributing area of each hillslope. Gregorian cases spanning 1999–2001 and 2099–2101 retained every physical day. In the mixed parent and eight treatments, daily channel runon matched the sum of surface, subsurface, tile and groundwater inflows from three independently decoded hillslopes through 2,192 days per run. Old exports held 6,588 PASS rows per run. The new export holds 6,576 unique physical rows. The parent showed 1,336 mismatched days with beta 3 and zero with beta 4 at report precision.

Use the standard ASCII Forest pair for analyses requiring component-specific hydrograph routing. This optional Linux release routes aggregate hillslope water and sediment. Model validation here covers calendar alignment, native accounting and workflow integration. Agronomic calibration and outlet nutrient routing require separate scientific evidence. [WQ host source contract](../docs/specs/source/palouse-wq-host.md)
