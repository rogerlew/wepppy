# Reproduce the Tall Grass and albedo tests

Use the [parent study](../../20261221_outcrop_neighbors/artifacts/reproduce.md) at WEPPpy 8fefddef9 for inputs, weather digests and comparison results. The parent scratch contains the original `base` soils, `hills` inputs and outputs, and the preserved executable copied from `/workdir/wepp-forest-rs/target/release/wepp-forest-rs` (1.2.2, checkout b24cc87199477cc120722b73690288a4e069376e). For a new parent run set PREV to its directory. This follow-up used scratch `/home/workdir/outcrop-grass.08IkJYP6`. Run from the follow-up WEPPpy checkout with a new D. Scripts write tables and a figure into this package.

```bash
set -euo pipefail
export PREV=/home/workdir/outcrop.oF8F0czv
export D=$(mktemp -d /home/workdir/outcrop-grass.XXXXXXXX)
export PYTHONPATH="$PWD" PYTHONDONTWRITEBYTECODE=1 TMPDIR="$D" MPLCONFIGDIR="$D/mpl" OPENBLAS_NUM_THREADS=1
A="$PWD/docs/work-packages/20261221_outcrop_grass_albedo/artifacts"
echo "622c4e511b047cd33cf7ed80e88becfc0bf798de00d538c1d0e46ed14327c731  $PREV/engine" | sha256sum -c -
for step in run_study frost_control evaluate contrasts plot
do
    /workdir/wepppy/.venv/bin/python "$A/$step.py"
done
```

## Treatments and outputs

The full grass cases use Disturbed management 71 (Tah_7670), 40% initial canopy, 60% initial rill and interrill cover, maximum leaf area index 5, root depth 0.4 m, and the [texture lookup](../../../../wepppy/nodb/mods/disturbed/data/disturbed_land_soil_lookup.csv). The PMET coefficients are 0.95 and 0.8. The parent supplies Armored Bare 998 and Bare 31. All runs use a 100 m by 10 m plane, station elevation, south aspect, hourly water balance, snow, and 0.75 initial saturation.

- [Run metrics](metrics.csv) contains 474 new simulations. The case field denotes grass (76 fixed), grade (54 representative slopes), management (38 grass on unchanged neighboring Bare soils), pm and alt (152 each), or frost (two additional Tall Grass PMET runs). For albedo tests the outcrop uses Armored Bare and the neighbor uses Tall Grass. Surface conductivity and daily mean effective conductivity are in mm/h. Water fluxes and closure are mm/year. The frozen day count covers all 100 years.
- [Albedo](albedo.csv) pairs 0.35 with 0.05. The alt runs omit both the PMET file and its declaration, retaining hourly balance. Differences are high minus low. Daily ET is Ep + Es + Er in H.wat. The maximum daily difference is in mm. The PMET comparison also checks equality with each unmodified reference water table.
- [Sites](sites.csv) and [contrasts](contrasts.csv) use PMET and original soil albedo. Columns ending in q measure mean annual surface runoff, et measures mean annual evapotranspiration and after2 excludes the first two years. Units are mm/year. The slope_r fields always give survey percent grades where available. Only reported cases use those grades. Each pair counts once per comparison.
- [Evaluation](evaluate.py) checks climate hashes, slopes, soil records, management, runfiles, finite daily data, dates and agreement with pass volumes. Each case has 36,524 daily rows. Area is 1,000 m², so one mm of outflow equals one m³. The largest absolute annualized residual was 0.073 mm/year. It subtracts surface runoff, lateral flow, drainage, ET and changes in total soil, snow and interception storage from precipitation, skipping the first day without prior storage.

## Where the model uses albedo

In the pinned Rust checkout, see `src/continuous/mod.rs` lines 560–578, 659–666, 1092–1106 and 1784–1807 for frost activation, PMET input selection and ET dispatch. The profile flag is the second integer of the counts record. It differs from the per-OFE `ksatadj` field. Disturbed defaults are set in [Soils](../../../../wepppy/nodb/core/soils.py#L280).

- `src/continuous/plant.rs` lines 128–146 use 0.77 times shortwave radiation in PMET.
- `src/continuous/daily_et.rs` lines 85–107 and 168 blend soil and vegetation albedo using a residue-dependent weight when leaf area is positive, and use soil albedo directly otherwise.
- `src/continuous/frost.rs` lines 1402–1428 use soil albedo in the heat balance unless snow exceeds 0.01 m, when the value is 0.5.

A separate attempted Armored Bare run with the profile flag enabled failed input validation with “combined internal and saturation conductivity adjustments are unsupported”. No output from that attempt enters any table. The [frost control](frost_control.py) uses the compatible neighboring Tall Grass soil only.
