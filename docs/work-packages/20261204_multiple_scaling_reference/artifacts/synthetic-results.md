# Initial daily revision probe

On 2026-12-04 UTC, the [probe](probe.py) called the local Python 3.12 wepppyo3 daily revision and read back the generated records. From the repository root run:

    /workdir/wepppy/.venv/bin/python docs/work-packages/20261204_multiple_scaling_reference/artifacts/probe.py

Module SHA-256: `da1c323a7fa95f147b825a0fa38cfb006ef4f8319b489eb6f77ac7c4f49f7882`. Each case supplies twelve copies of its January normal. The source has one 10 mm storm lasting two hours with Tmax/Tmin of 3/1 °C and one dry day. The labels describe hypothetical locations represented by numeric arrays.

| Reference scenario | Reference → hill precipitation (mm) | Written storm (mm) | Written Tmax/Tmin (°C) |
| --- | --- | --- | --- |
| Equal normals | 40 → 40 | 10 | 3 / 1 |
| Centroid | 40 → 60 | 15 | 0 / 0 |
| Drier station | 10 → 60 | 60 | −2 / −2 |
| Wetter station | 120 → 60 | 5 | 6 / 4 |
| Dry centroid | 0.1 → 60 | 6000 intended, merged fields | 0 / 0 |
| Near-zero station | 0.001 → 60 | 60000 after denominator floor, merged fields | −2 / −2 |
| Inverted daily temperature after offset | 40 → 40 | 10 | 0.5 / 0.5 after midpoint repair |

Every dry day stayed dry. Duration stayed two hours, so the drier station case raises mean storm intensity from 5 to 30 mm/h. The inversion case started at 3/1 °C, with normal offsets of −5/+2 °C. Both provisional temperatures collapse to their midpoint. The drier station case keeps the uploaded dewpoint of 0 °C above the revised daily maximum of −2 °C.

With the dry centroid, the written row begins `1  1 20236000.0`. With the near-zero station, it begins `1  1 202360000.0`. Each yields twelve whitespace-separated fields in a thirteen-column daily format. The writer completed both calls. This establishes a serialization failure independent of reference mode. Reproduce at the formatting boundary and verify a corrected line through the actual parser and WEPP before selecting a repair.

These fixtures isolate arithmetic and writing. They do not exercise coordinate selection, PRISM acquisition, breakpoint storms, report warnings or a downstream WEPP run. They provide no estimate of field frequency or calibrated warning thresholds.
