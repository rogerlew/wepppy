# Disable automatic project recording on wepp1

## Decision

The production web service sets `PROFILE_RECORDER_ENABLED` to `"false"` in [the wepp1 override](../../../docker/docker-compose.prod.wepp1.yml). Ordinary pages skip the recorder wrapper. Job polling, report requests, session heartbeats and live updates continue. This removes the extra web requests and shared storage writes that background polling generated. Moving the same traffic to another service would retain that work.

The [recording policy](../../../wepppy/profile_recorder/PROFILE_TEST_ENGINE_SPEC.md#recording-policy) preserves intentional capture. A project with the boolean `profile_recorder_assembler_enabled = true` in its saved Ron settings opts in. The [profile preset](../../../wepppy/nodb/configs/disturbed-wbt-profile.cfg) provides an example. Use a test environment with the shared profile data root for promotion and playback. The production web and playback containers did not share that mount at inspection. Existing logs and promoted profiles remain intact.

## Baseline on December 22, 2026

From 22:20 to 23:52 UTC, wepp1 ran revision `b5038e14f`. The sample covers browser events received from 38 projects. The sample used the last 12 MB of each available project event log for runs seen in successful RQ-engine requests. Starts and completions were counted independently by receipt time, so totals can differ. Recorder batches may contain several events. Event counts cannot establish POST totals.

| Recorded work | Observations |
| --- | ---: |
| Job status and job information events | 7,868 |
| Stream token events | 772 |
| Other browser events | 668 |
| Total events | 9,308 |

Caddy logged 17 upstream 502s on Flask routes. Twelve involved recorder submissions, four involved session heartbeats and one involved CAP verification. The failed Landuse GET surfaced in the browser after 64 seconds. No matching proxy error established its cause.

Across [211 recorded successful Flask responses](20261222-flask-sample.csv) the browser median was 2.54 seconds and p95 was 11.44 seconds. These include client, transfer and parsing time. Caddy error logs omit successful requests. Disabling capture removes the ordinary browser history that supplied these timings. No replacement telemetry or latency improvement is claimed.

## Verify a rollout

Use the [production deployment policy](../production-deployment-policy.md) and the existing release process. Check the effective web service environment and the served controller build. Use a disposable ordinary run and a separate explicit capture run.

1. Reload the ordinary project with browser network recording enabled. Load the Landuse report, start a job and observe a job-status poll. Confirm the report renders, job status updates and no request targets `recorder/events`.
2. Compare the existence and length of `_logs/profile.events.jsonl` before and after. Expect no creation or growth. An old tab can still send events until refreshed. A valid authorized submission gets HTTP 204 even when discarded, so response status alone cannot verify the change.
3. Repeat on the explicit capture project. Confirm a new sanitized event in its own log. In a configured test environment also verify its draft and replay a promoted profile.
4. Record the release and observation window here. Compare heartbeat failures separately from recorder failures. Measure report timing with the same browser workflow on both builds. A reduction in recorder errors alone says nothing about report latency.

## Recovery

To restore automatic recording, remove the wepp1 override setting or set it to `"true"` in an approved release. Retain the inherited web environment. Reload open pages after activation. No log cleanup or data migration is needed. Events skipped during the disabled period cannot be recovered.
