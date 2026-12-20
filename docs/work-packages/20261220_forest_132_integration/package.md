# Integrate WEPP-Forest 1.3.2

**Closed for local integration on December 20, 2026 UTC.** [PR 866](https://github.com/rogerlew/wepppy/pull/866) delivers the verified pair, source links, receipts, catalog and report support. See [validation](artifacts/20261220_validation.md). Production rollout and visualization remain separate.

Started 2026-12-20 15:43 UTC. [Tracker](tracker.md) · [ExecPlan](prompts/completed/implementation.md) · [Controls](compliance-matrix.md)

Replace the 261220 development pair with the published Linux 261221 pair. Scientists should be able to cite the exact release that produced a result and retrieve its source without relying on the current installation or contacting a service when opening a page.

WEPPpy owns selection, execution, receipts, output validation, archives, reports, downloads and documentation. The Rust project owns the release and science. The PI and university own award reporting and legal conclusions. Security impact is high because this changes trusted execution and consumes restored records. Require dedicated security and correctness reviews.

Use the existing runner, receipt files, project archive, catalog and templates. No new dependency, service, queue, privilege or deployment topology. Keep the 6 GiB pass budget, aliases, unqualified combinations and unrelated defaults. Exclude production rollout, tracing controls, maps and new scientific calculations. Do not rewrite saved projects.

Acceptance requires paired trust checks, readback of native artifacts, safe historical reads, visible citation and source access, operator documentation, recovery evidence and focused and broad test results. Report unverified deployment boundaries separately.

## Hillslope sediment tracing and capacity planning

### When to trace hillslope sediment

Leave tracing off for channel budgets. Every watershed Parquet run writes the daily channel table. Turn tracing on to ask which hillslopes supplied sediment that reached the outlet in a given year. The model labels sediment as it enters the network and follows each source through transport, deposition and later pickup. A storm can deliver material deposited years earlier. The annual table attributes that mass to the original hill in the year it leaves the outlet. It excludes material originating in channels.

Keep the threshold at zero for complete attribution. A positive cutoff labels only new hill-days whose combined dry mass over five particle classes meets or exceeds the cutoff. Previously labeled sediment keeps moving. Physical routing and both ratio denominators stay the same, so filtered delivery and ratios are lower bounds. A zero can mean the event was filtered out.

### What to expect from routing time and memory

With tracing off, the [eight-worker study](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/68f562e33b2a3d85806628cc7fb056eae4a0d7b7/docs/work-packages/20261220_optional_hillslope_tracing/results.md) measured median elapsed increases of 0.63% to 3.36% over optimized routing across three cases. The 46-year hourly case took 835 s before these additions, 840 s with just the daily writer and 845 s with tracing disabled. Each build ran three times per case. All 27 runs passed physical output comparisons.

With exact tracing, the main cost is carrying many source labels downstream, especially where deposits persist between years. Writing the annual file costs comparatively little. The [earlier development study](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/68f562e33b2a3d85806628cc7fb056eae4a0d7b7/docs/work-packages/20261219_watershed_sediment_outputs/comparison.md) compared optimized routing with **both** additions enabled.

| Hourly watershed | Elapsed time | Peak process memory |
| --- | ---: | ---: |
| 1,000 hills, 400 reaches, 3 years | 16.50 → 17.40 s (+5.5%) | 161 → 181 MiB |
| 50,000 hills, 20,000 reaches, 3 years | 628 → 725 s (+15.4%) | 4,729 → 6,047 MiB |
| 1,740 hills, 723 reaches, 46 years | 625 → 1,167 s (+86.8%) | 1,194 → 1,286 MiB |

The first row uses three-run medians. The two larger cases had one run per build. Worker allocations differed between studies. Compare within each row only. These are development measurements. Deployment performance depends on workload and hardware. Time a representative history with and without tracing and measure peak memory before scheduling concurrent jobs. Pass memory is only part of process memory.

In a [separate 46-year trial](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/68f562e33b2a3d85806628cc7fb056eae4a0d7b7/docs/work-packages/20261219_hillslope_event_threshold/package.md), 10 and 100 kg cutoffs reduced elapsed time by 2.07% and 7.95% against exact tracing. They omitted just 0.00408% and 0.08271% of attributed outlet mass but turned 3,055 and 9,377 of 51,141 positive hill-years into zeros (5.97% and 18.34%). Each setting ran once on shared hardware. Check local errors before trading attribution for speed.

WEPPpy keeps tracing off for generated runs. For a prepared watershed use `trace_hillslope_sediment = true` under `[routing]` and retain `hillslope_event_threshold_kg = 0` unless documenting a filtered analysis. The 6 GiB pass budget does not cap tracing memory. Compare physical files and the annual table metadata on reruns.
