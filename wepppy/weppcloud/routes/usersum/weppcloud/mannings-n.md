# Manning's n roughness tables

In [WEPP Advanced Options → Channel Parameters](wepp-advanced-options.md#7-channel-parameters), match the channel bed, banks, vegetation and flow stage to the closest description. Use the **Normal** column as a reference and compare the **Minimum** and **Maximum** values for that condition.

WEPP uses `chnn` for total roughness including vegetation and `chnnbr` for bare soil in the channel. **Keep `chnn` greater than `chnnbr`.** Choose a description for each input. Each row gives a range for one condition.

- [Natural streams](#natural-streams) and [floodplains](#floodplains)
- [Excavated or dredged channels](#excavated-or-dredged-channels) and [lined or constructed channels](#lined-or-constructed-channels)
- [Partly full closed conduits](#partly-full-closed-conduits) and [corrugated metal pipe](#corrugated-metal-pipe)

A dash (—) marks a value the [source](#source) leaves blank.

## Natural streams

These values cover small streams less than 100 ft wide at the water surface during flood stage.

### Main channels

| Channel condition | Minimum | Normal | Maximum |
| --- | ---: | ---: | ---: |
| Straight, clean channel at full stage, without rifts or deep pools | 0.025 | 0.030 | 0.033 |
| Straight channel at full stage with more stones and weeds | 0.030 | 0.035 | 0.040 |
| Winding, clean channel with pools and shoals | 0.033 | 0.040 | 0.045 |
| Winding channel with pools, shoals, scattered weeds and stones | 0.035 | 0.045 | 0.050 |
| Winding channel with weeds and stones at lower stages, with more ineffective slopes and sections | 0.040 | 0.048 | 0.055 |
| Winding channel with pools, shoals, weeds and more stones | 0.045 | 0.050 | 0.060 |
| Slow flow through deep, weedy pools | 0.050 | 0.070 | 0.080 |
| Very dense weeds and deep pools, or a floodway with dense trees and underbrush | 0.075 | 0.100 | 0.150 |

### Mountain streams

The channel bed has no vegetation. High water submerges trees and brush along the usually steep banks.

| Bed material | Minimum | Normal | Maximum |
| --- | ---: | ---: | ---: |
| Gravel and cobbles with occasional boulders | 0.030 | 0.040 | 0.050 |
| Cobbles mixed with large boulders | 0.040 | 0.050 | 0.070 |

## Floodplains

| Land cover and season | Minimum | Normal | Maximum |
| --- | ---: | ---: | ---: |
| Pasture without brush, short grass | 0.025 | 0.030 | 0.035 |
| Pasture without brush, tall grass | 0.030 | 0.035 | 0.050 |
| Cultivated land without a crop | 0.020 | 0.030 | 0.040 |
| Mature crops planted in rows | 0.025 | 0.035 | 0.045 |
| Mature field crops | 0.030 | 0.040 | 0.050 |
| Heavy weed growth with scattered brush | 0.035 | 0.050 | 0.070 |
| Sparse brush and trees in winter | 0.035 | 0.050 | 0.060 |
| Sparse brush and trees in summer | 0.040 | 0.060 | 0.080 |
| Moderate to dense brush in winter | 0.045 | 0.070 | 0.110 |
| Moderate to dense brush in summer | 0.070 | 0.100 | 0.160 |
| Dense, straight willows in summer | 0.110 | 0.150 | 0.200 |
| Cleared land with stumps and no sprouts | 0.030 | 0.040 | 0.050 |
| Cleared land with dense sprouts on stumps | 0.050 | 0.060 | 0.080 |
| Dense timber, few fallen trees and little undergrowth, water below branches | 0.080 | 0.100 | 0.120 |
| Dense timber, few fallen trees and little undergrowth, water reaching branches | 0.100 | 0.120 | 0.160 |

## Excavated or dredged channels

### Straight, uniform earth channels

| Bed and vegetation | Minimum | Normal | Maximum |
| --- | ---: | ---: | ---: |
| Newly excavated, clean earth | 0.016 | 0.018 | 0.020 |
| Weathered, clean earth | 0.018 | 0.022 | 0.025 |
| Clean gravel with a uniform cross section | 0.022 | 0.025 | 0.030 |
| Short grass with scattered weeds | 0.022 | 0.027 | 0.033 |

### Winding earth channels with slow flow

| Bed and banks | Minimum | Normal | Maximum |
| --- | ---: | ---: | ---: |
| Bare channel without vegetation | 0.023 | 0.025 | 0.030 |
| Grass mixed with weeds | 0.025 | 0.030 | 0.033 |
| Deep channel with dense weeds or aquatic plants | 0.030 | 0.035 | 0.040 |
| Earth bed with rubble banks | 0.028 | 0.030 | 0.035 |
| Stony bed with weeds on the banks | 0.025 | 0.035 | 0.040 |
| Cobble bed with clean banks | 0.030 | 0.040 | 0.050 |

### Dredging, rock cuts and unmaintained channels

| Channel condition | Minimum | Normal | Maximum |
| --- | ---: | ---: | ---: |
| Dragline excavation or dredging, no vegetation | 0.025 | 0.028 | 0.033 |
| Dragline excavation or dredging, sparse brush on banks | 0.035 | 0.050 | 0.060 |
| Rock cut with a smooth, uniform surface | 0.025 | 0.035 | 0.040 |
| Rock cut with an uneven, jagged surface | 0.035 | 0.040 | 0.050 |
| Uncut, dense weeds reaching the water surface | 0.050 | 0.080 | 0.120 |
| Clean bed with uncut brush on banks | 0.040 | 0.050 | 0.080 |
| Clean bed with uncut brush on banks at the highest flow stage | 0.045 | 0.070 | 0.110 |
| Dense, uncut brush at high stage | 0.080 | 0.100 | 0.140 |

## Lined or constructed channels

### Cement, wood and concrete

| Material and finish | Minimum | Normal | Maximum |
| --- | ---: | ---: | ---: |
| Neat cement surface | 0.010 | 0.011 | 0.013 |
| Cement mortar | 0.011 | 0.013 | 0.015 |
| Planed wood without treatment | 0.010 | 0.012 | 0.014 |
| Planed wood treated with creosote | 0.011 | 0.012 | 0.015 |
| Unplaned wood | 0.011 | 0.013 | 0.015 |
| Wood planks with battens | 0.012 | 0.015 | 0.018 |
| Wood covered with roofing paper | 0.010 | 0.014 | 0.017 |
| Trowel-finished concrete | 0.011 | 0.013 | 0.015 |
| Float-finished concrete | 0.013 | 0.015 | 0.016 |
| Finished concrete with gravel on the bed | 0.015 | 0.017 | 0.020 |
| Unfinished concrete | 0.014 | 0.017 | 0.020 |
| Gunite with an even cross section | 0.016 | 0.019 | 0.023 |
| Gunite with a wavy cross section | 0.018 | 0.022 | 0.025 |
| Concrete over well-excavated rock | 0.017 | 0.020 | — |
| Concrete over uneven excavated rock | 0.022 | 0.027 | — |

### Channels with different bed and bank materials

| Bed and sides | Minimum | Normal | Maximum |
| --- | ---: | ---: | ---: |
| Float-finished concrete bed, mortared dressed stone sides | 0.015 | 0.017 | 0.020 |
| Float-finished concrete bed, mortared random stone sides | 0.017 | 0.020 | 0.024 |
| Float-finished concrete bed, plastered cement rubble masonry sides | 0.016 | 0.020 | 0.024 |
| Float-finished concrete bed, cement rubble masonry sides | 0.020 | 0.025 | 0.030 |
| Float-finished concrete bed, dry rubble or riprap sides | 0.020 | 0.030 | 0.035 |
| Gravel bed, formed concrete sides | 0.017 | 0.020 | 0.025 |
| Gravel bed, mortared random stone sides | 0.020 | 0.023 | 0.026 |
| Gravel bed, dry rubble or riprap sides | 0.023 | 0.033 | 0.036 |

### Other linings

| Material and finish | Minimum | Normal | Maximum |
| --- | ---: | ---: | ---: |
| Glazed brick | 0.011 | 0.013 | 0.015 |
| Brick set in cement mortar | 0.012 | 0.015 | 0.018 |
| Cemented rubble masonry | 0.017 | 0.025 | 0.030 |
| Dry rubble masonry | 0.023 | 0.032 | 0.035 |
| Dressed ashlar or stone paving | 0.013 | 0.015 | 0.017 |
| Smooth asphalt | 0.013 | 0.013 | — |
| Rough asphalt | 0.016 | 0.016 | — |
| Vegetation | 0.030 | — | 0.500 |

## Partly full closed conduits

| Conduit material and condition | Minimum | Normal | Maximum |
| --- | ---: | ---: | ---: |
| Smooth brass | 0.009 | 0.010 | 0.013 |
| Lockbar or welded steel | 0.010 | 0.012 | 0.014 |
| Riveted or spiral steel | 0.013 | 0.016 | 0.017 |
| Coated cast iron | 0.010 | 0.013 | 0.014 |
| Uncoated cast iron | 0.011 | 0.014 | 0.016 |
| Black wrought iron | 0.012 | 0.014 | 0.015 |
| Galvanized wrought iron | 0.013 | 0.016 | 0.017 |
| Corrugated metal subdrain | 0.017 | 0.019 | 0.021 |
| Corrugated metal storm drain | 0.021 | 0.024 | 0.030 |
| Neat cement surface | 0.010 | 0.011 | 0.013 |
| Cement mortar | 0.011 | 0.013 | 0.015 |
| Straight concrete culvert without debris | 0.010 | 0.011 | 0.013 |
| Concrete culvert with bends, connections and some debris | 0.011 | 0.013 | 0.014 |
| Finished concrete | 0.011 | 0.012 | 0.014 |
| Straight concrete sewer with manholes and inlets | 0.013 | 0.015 | 0.017 |
| Unfinished concrete cast in steel forms | 0.012 | 0.013 | 0.014 |
| Unfinished concrete cast in smooth wood forms | 0.012 | 0.014 | 0.016 |
| Unfinished concrete cast in rough wood forms | 0.015 | 0.017 | 0.020 |
| Wood staves | 0.010 | 0.012 | 0.014 |
| Treated laminated wood | 0.015 | 0.017 | 0.020 |
| Ordinary clay drain tile | 0.011 | 0.013 | 0.017 |
| Vitrified clay sewer | 0.011 | 0.014 | 0.017 |
| Vitrified clay sewer with manholes and inlets | 0.013 | 0.015 | 0.017 |
| Vitrified clay subdrain with open joints | 0.014 | 0.016 | 0.018 |
| Glazed brick | 0.011 | 0.013 | 0.015 |
| Brick lined with cement mortar | 0.012 | 0.015 | 0.017 |
| Brick sanitary sewer with slime, bends and connections | 0.012 | 0.013 | 0.016 |
| Brick sewer with a smooth, paved invert | 0.016 | 0.019 | 0.020 |
| Cemented rubble masonry | 0.018 | 0.025 | 0.030 |

## Corrugated metal pipe

Match the corrugation pattern and dimensions to the pipe diameter. All dimensions are in inches.

| Corrugation | Dimensions (in) | Diameter (in) | Manning's n |
| --- | ---: | ---: | ---: |
| Annular | 2.67 × 1/2 | All | 0.024 |
| Helical | 1.50 × 1/4 | 8 | 0.012 |
| Helical | 1.50 × 1/4 | 10 | 0.014 |
| Helical | 2.67 × 1/2 | 12 | 0.011 |
| Helical | 2.67 × 1/2 | 18 | 0.014 |
| Helical | 2.67 × 1/2 | 24 | 0.016 |
| Helical | 2.67 × 1/2 | 36 | 0.019 |
| Helical | 2.67 × 1/2 | 48 | 0.020 |
| Helical | 2.67 × 1/2 | 60 | 0.021 |
| Annular | 3 × 1 | All | 0.027 |
| Helical | 3 × 1 | 48 | 0.023 |
| Helical | 3 × 1 | 54 | 0.023 |
| Helical | 3 × 1 | 60 | 0.024 |
| Helical | 3 × 1 | 66 | 0.025 |
| Helical | 3 × 1 | 72 | 0.026 |
| Helical | 3 × 1 | 78 or larger | 0.027 |
| Unspecified | 6 × 2 | 60 | 0.033 |
| Unspecified | 6 × 2 | 72 | 0.032 |
| Unspecified | 6 × 2 | 120 | 0.030 |
| Unspecified | 6 × 2 | 180 | 0.028 |

## Source

Adapted from [FishXing 3.0 Beta, *Manning's n Values* (2006)](https://web.archive.org/web/20200811061838/https://www.fsl.orst.edu/geowater/FX3/help/8_Hydraulic_Reference/Mannings_n_Tables.htm), archived by the Internet Archive on August 11, 2020. FishXing credits Chow (1959) for channels and partly full conduits and the American Iron and Steel Institute (AISI, 1980) for corrugated metal pipe.
