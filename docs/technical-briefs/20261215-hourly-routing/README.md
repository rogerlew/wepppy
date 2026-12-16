# Hourly water and sediment routing in WEPP-Forest

**TB-20261215-HOURLY · Review draft 0.2 · 15 December 2026**

The brief follows a six-hour storm through soil storage, surface return, hillslope
erosion, the binary pass and the channel bed. It contrasts storms of equal depth,
explains the two HBP 2.1 layouts and compares daily event reconstruction with
hourly routing. See the [review record](publication-review.md) and
[series guide](../AUTHORING.md).

## Read or rebuild the draft

From this directory, use TeX Live, Poppler and Python 3. The six figures are
included. No model installation, network access or project files are needed
to compile the PDF.

```bash
sh build.sh
python3 verify.py /path/to/wepp-forest-rs
```

The build produces `build/main.pdf` and selectable text in `build/main.txt`.
Verification reads the [manifest](publication-manifest.json), local evidence
and Git objects at the pinned model revision. It checks the PDF, storm tables,
hourly pass and channel sums, trial statistics, consumer behavior recorded in
the tables and all three outlet hydrographs. For an optional figure rebuild use
`python3 figures.py` with NumPy, pandas and Matplotlib before compiling.
PDF metadata and fonts can differ between installations. Review any byte
differences against the manifest before updating a figure.

## Reproduce the storm and consumer tests

Use a fresh output directory. The replay builds the model at
`76ad74f49b61a13c52efc6d0408770bc8c57ad4f` with Cargo and the locked dependency
set. The study used Rust 1.92.0 on Linux, Python 3.12, NumPy and PyArrow.
The consumer test extracts the Linux CPython 3.12 extension from the
[WEPPpy Docker pin](https://github.com/rogerlew/wepppy/blob/39a097ca08b2a2737b3a84299712b80375e2c6c7/docker/Dockerfile)
in the wepppyo3 Git repository. It runs independently of an installed module.

```bash
scratch=$(mktemp -d)
python3 replay.py /path/to/wepp-forest-rs "$scratch/results"
python3 consumers.py /path/to/wepppyo3 "$scratch/results"
python3 compare_flow.py "$scratch/results"
for name in storms hillslope channel consumers outlet_flow outlet_stats
do
    cmp "$name.csv" "$scratch/results/$name.csv"
done
```

Each simulation begins on the first day of the one-year Grand Lake example.
Days 1 through 3 receive 80 mm over 12 hours each. Day 4 receives 80 mm over
1.3, 6 or 12 hours. The dimensionless time to peak is 0.1 and the peak to
mean intensity ratio is 3.1. The channel and hillslope use the same climate.
No uncommitted project files or observed storms enter this test.

- [Storms](storms.csv) lists day 4 depths, peaks and network budgets. The
  watershed peak uses MC4 endpoints. The full year runs under both sediment
  allocations with the default storage parameters.
- [Hillslope hours](hillslope.csv) combines the trace with the event record
  read by [the pass extractor](read_pass.rs). Net rain comes from increments
  in cumulative liquid, direct flow from total surface water less return.
  Hour 1 begins at midnight. Very small differences reflect trace precision.
- [Channel steps](channel.csv) gives mean flow and the total of five exported
  class masses for each 600 s step. The alternative assigns loads by water
  share over the complete history. The script checks identical flows.
- [Consumer results](consumers.csv) records daily row counts and the weighted
  routing outcome. Day 4 fields give volume in cubic meters, peak in cubic
  meters per second, duration in seconds and gross exchange in kilograms.
  The paired and SRC3 runs use identical hillslope physics. The 2.0 control
  changes the water balance to daily. Its values need not match either 2.1 run.

## Outlet comparison in Figure 5

[The comparison script](compare_flow.py) uses a scratch copy of the six-hour
case and requests all 144 ten-minute outlet samples in `chan.out`. Both full
runs use MC4, identical weather and one complete year of simulation from day 1.
The daily arm uses the legacy daily pass logic preserved in the pinned build.
It is not a replay of a historical executable. The double exponential in
`distribute_storm` follows Forest `src/chrqin.for` at
`23918d27f54dde8e45ee55b244080f1091fec517`. For this shaped event, the peak
time is duration divided by 2.67. The routine rescales sampled ordinates to
conserve the supplied volume. Flat events and sub-step storms use other rules.

For panel B, the script builds a separate diagnostic executable. On day 4 only,
after the local water calculation, it sends the paired hill's surface volume
and peak through the same daily reconstruction with the six-hour storm duration.
The paired equivalent duration would force a flat source. The script checks
all earlier routed samples, identical daily inflow and the original hourly
run's day 4 event. This control tests water timing only.

[Outlet samples](outlet_flow.csv) include the previous midnight endpoint.
[Daily summaries](outlet_stats.csv) record peak, time, volume and residual.
The first two hours use the trapezoidal integral from midnight through 7,200 s.
Figure 5 shows endpoints. Figure 6 uses the means of successive endpoints.
Absolute day 4 residuals were below 0.005 cubic meters in these three runs.
Negative MC4 coefficients in the example warrant caution. Agreement of the
integrated flows with the daily report does not establish general water closure.

## Reused evidence

[Profile results](profiles.csv) reproduce the 60 Disturbed profiles from
`20261214_hourly_sediment`. Figure 3 uses `oct10`, `day` and `byhour`. The
runoff trial selected days with a positive climate peak, no control melt and
positive April and control peaks, grouping by control water sources. These
profiles share synthetic weather. Counts describe slope-days across profiles.

The early multi-element comparison is the retained `20261214_hourly_event`
trial against parent `911211c`, before the separate winter repair. These profile studies
were reused from the model repository.
