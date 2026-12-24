# Delineation correctness and user experience

Reviewed on 2026-12-24 UTC against [DHS-1](20261224_contract_decision.md) and [Delineation results](../../../ui-docs/contracts/delineation-results.md). Base `410ae9879`, reviewed contract `bd1cbcad7` at 16:39 UTC, implementation `4a17b25ff`. The contract precedes the implementation on the branch.

## User outcome and failure class

A missing vector on the web host immediately after delineation interrupted the map. See the [incident timeline](../package.md#evidence-and-scope). A raster pass does not establish vector visibility. The same assumption applied to netful and pass-two channels. All three authorized file readers and both controller variants are covered. The HTML report loads independently. The outlet marker and report already retry their saved snapshot after 100 and 200 ms. They were unchanged. Ordinary loads of unrelated layers and downstream queries are outside the incident path.

## Valid states and error policy

| State | Behavior and evidence |
| --- | --- |
| Absent vector | The decorated routes return a no-store 404 with a specific error code. Direct reads of a real missing file followed by a real empty collection pass for all three routes. A current build waits 1, 2, 4, 8 and 16 seconds, then offers a reload. |
| Present or empty vector | Successful GeoJSON retains the original stream or run name. Empty feature collections are valid. A delayed peer never restarts a successful layer. |
| Denial, malformed or unrelated failure | Authorization refusal precedes file lookup. Invalid JSON still raises at the original parsing boundary. A generic 404 or 403 gets one request and a separate notice. The report remains visible in either arrival order. |
| Historical or superseded job | Initial polling for an older job cannot trigger another map refresh. A later job, map request or pass-two result supersedes old reads. Reversed and duplicate completions start at most one pair. |
| Missing, empty or corrupt summary | The base summary, area and existing cautions remain. A malformed metric such as a boolean length, negative value or nonfinite slope cannot enter the statistics. A complete peer metric still displays. |
| Current or legacy hillslopes | Generated Parquet and legacy dictionaries cover zero, decimal boundaries, slopes at and above 1.0, odd and even medians and a length of exactly 300 m. The cutoff is strict. |
| Single or multiple OFEs | Disabled projects ignore stale counts. Complete counts include one OFE and exclude unrelated IDs. Incomplete counts or missing WEPP state leave the other statistics visible. |

## Artifact and browser evidence

Forest Chromium loaded the candidate bundle built at `2026-12-24T16:57:49Z`, the report HTML rendered by the actual Flask view and the foundation stylesheet. The disposable fixture used test forms, intercepted HTTP responses, stub map rendering, unit formatting and no live stream. It exercised the real HTTP, control and layer-loading code. A tagged first 404 showed the wait notice beside the loaded report. The next subcatchment read succeeded. There were two subcatchment requests, one channel request and one report request. Both layers registered. A subsequent 403 survived another report load without a retry. No horizontal overflow at 375 or 900 pixels.

The Forest austere-inaction vectors contain 89 polygon features for 71 distinct hillslope IDs and 29 distinct channels. The repository's austere_inaction Parquet produced a 234.19 m mean, 192.43 m median and 22 lengths over 300 m. The screenshot uses synthetic segment counts of one through four keyed by the 71 real IDs. These counts exercise the MOFE display and are not measurements from that project. No production job was submitted. No generated project data, archive behavior, access requirements or model inputs changed.

![Hillslope Statistics with length metrics, seven slope ranges and illustrative OFE counts](hillslope-statistics.png)

## Independent findings and verdict

- The statistics reviewer approved with a low finding at 16:49 UTC. Booleans could be counted as 0 or 1. The reader now excludes them. Added regressions for incomplete measurements and missing WEPP state. The reviewer independently checked the two repository Parquet fixtures.
- The map reviewer initially requested changes. Restored job IDs could start new waits, a late error could replace the report, and a failed channel read could leave a progress message. Fixed both controller variants and removed the duplicate legacy channel bootstrap read. The reviewer approved after repeating a probe with the real control base at 16:57 UTC. RQ truncates end times to seconds. The additional navigation-second regression keeps a potentially current job eligible in that second.
- Candidate behavior accepted for PR review. A fixture cannot establish production NFS timing or verify a deployed release. Monitor the first week following any rollout as described in the [tracker](../tracker.md).
