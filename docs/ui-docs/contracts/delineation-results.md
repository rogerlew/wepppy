# Delineation results

Approved scope 2026-12-24 UTC. Verified in the candidate checkout. Release pending.

## Map files after completion

Shared storage can expose a completed job and its rasters before the web host can open the corresponding vector. After authorization and run selection, a missing requested file at resources/netful.json, resources/channels.json or resources/subcatchments.json returns HTTP 404 with error.code `delineation_map_unavailable` and a safe message. Preserve successful GeoJSON, including empty collections. Preserve existing handling for access failures, missing context, malformed JSON, permission and other errors. No server sleep.

In both controller variants, request the map immediately on build completion. Keep the channel pass check after channel construction. After subcatchment construction request the subcatchment and pass-two channel vectors independently, including when only watershed abstraction completion arrives. One refresh per build suffices. A duplicate or later completion must not restart the map wait. Keep the report independent.

Only a current completion may repeat a read on that specific missing-file signal. Follow the existing channel schedule of 1, 2, 4, 8 and 16 seconds between attempts, with fresh requests. The existing channel pass and the subsequent vector read each have their own budget. A later pass-two refresh supersedes any pending pass-one result. Report success must not erase a pending or failed map notice. Give visible waiting feedback and, on exhaustion, a message that the files are still unavailable and reloading will check again. A successful layer should not be fetched again for its peer. Ignore superseded retries and late results. Ordinary page loads and other errors keep single reads. Do not requeue jobs. Keep the existing outlet marker and fragment behavior.

## Hillslope Statistics

Append a supplementary **Hillslope Statistics** pane to the existing subcatchments report. Match the Terrain Conditioning Diagnostics summary pane, small heading and definition list. Retain counts, area, drop analysis and boundary cautions. Use accessible compact distributions with interval or OFE count, hillslope count and percentage. Explain OFE as overland flow element.

Use one observation per hillslope from the active watershed summary. Use stored length in metres for the arithmetic mean, median and count strictly greater than 300 m. Calculate before rounding and respect the report's length unit display. Keep the 300 m cutoff fixed regardless of clipping settings. Use scalar slope (rise/run), with intervals of width 0.1 inclusive at the lower edge and exclusive at the upper. For example, 0.1 belongs in 0.1 to less than 0.2. Include slopes at and above 1.0. Display occupied bins in ascending order. Each percentage is the share of hillslopes in that distribution, rounded to one decimal place, without area weighting.

Only in multi-OFE projects, group hillslopes by their actual saved number of OFEs, including one, joined by hillslope ID. Ignore entries for unrelated hillslopes. Do not infer segment counts from lengths or settings. An incomplete metric must not silently undercount. Omit unavailable metrics or distributions and indicate incomplete coverage when other metrics are shown. Omit the supplementary pane when no usable observations exist. Malformed optional inputs must leave the original report accessible. Do not modify run artifacts, settings or model inputs.
