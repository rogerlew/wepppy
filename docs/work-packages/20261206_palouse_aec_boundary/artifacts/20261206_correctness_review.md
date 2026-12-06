# Regional boundary correctness review

## Geometry and source

All six requested categories occur in the pinned raster. The full-resolution counts below are independent of the display sample in the [comparison map](boundary.png).

| Class | Stable pixels | Dynamic pixels |
| --- | ---: | ---: |
| Annual Crop | 2,747,871 | 3,659,406 |
| Annual Crop Fallow Transition | 3,010,824 | 4,855,628 |
| Grain Fallow | 6,642,141 | 6,521,620 |

The native-grid candidate set includes both outer corners on both sides of each occupied row. Every other selected cell on that row lies inside their rectangle. The convex hull of these rectangles therefore equals the hull of all selected cell footprints, including isolated cells. Sampling each native hull edge at intervals of at most 100 m captures curvature during reprojection. Simplification expands each retained supporting line to the furthest source point with a 1 m rounding margin.

The initial 750 m simplification produced 20 distinct vertices. It covers the unsimplified map hull and increases area by 0.0669% in the contract's map coordinates. Its approximate geodesic area is 141,755 km². The bounding box extends from 121.4382° W to 115.8756° W and from 44.4185° N to 48.9970° N. Reading the published artifact and regenerating it produced identical bytes.

## Accepted refinement

The released 30 m simplification yields 45 vertices and covers the transformed source hull. Its area exceeds the unsimplified hull by 0.0051%, and the maximum measured boundary deviation is 30.2 m. Roughly 0.65% of the selected crop area lies north of 48°N, estimated by grouping the 30 m pixels into 1.5 km cells and using cell-center latitude. The owner reviewed the [six-class mask at the northern tip](northern-mask-detail.png) and accepted inclusion of these outlying pixels. The run map requests a versioned static URL to refresh the outline across releases.

## User-visible behavior

The comparison map shows why there are long straight edges and interior areas without selected pixels. These follow from including the outermost crop pixels in one convex region. The new region includes Ritzville and Pendleton. Some eastern edges of the former EPA ecoregion also fall outside the new outline. The gate and the rendered map reference the same asset, including projects already using that URL. The raster used to assign management remains separate.
