# Keep Browse links usable while directory counts load

## Purpose and context

A visitor should be able to open a folder even while another folder is
being counted. The Browse Starlette service serves the HTML tree and Files
API from the same worker. NoDir here means a runtime-managed directory
such as climate.

## Progress

- [x] 2026-12-19 18:37 UTC: identified gating scans and drafted the contract.
- [x] 2026-12-19 18:52 UTC: Review and commit the contract before implementation.
- [x] 2026-12-19 19:04 UTC: Separate child counts, offload scans, exercise routes and browser, review.

## Surprises & Discoveries

An isolated root took 45 ms and shared-worker reproduction took 2076 ms.
Production count warnings lacked attribution, so their run is unknown.

## Decision Log

2026-12-19, Codex: use one optional, authorized page request to limit fan-out.
Keep explicit Files API metadata available to existing clients.

## Plan of work and concrete steps

From the repository root, first verify the checkpoint via git log. In
wepppy/microservices/browse/listing.py separate row formatting from counting.
In flow.py reuse page selection and offload NoDir work. Check files_api.py
for shared blocking scans. In wepppy/weppcloud/routes/browse/templates/browse/directory.htm
fetch the optional JSON and update exact matching rows as text. Use existing
asyncio and browser facilities. Do not change storage or install services.

## Validation and acceptance

Run wctl run-pytest tests/microservices/test_browse_routes.py and adjacent
Browse tests. Verify a real browser can navigate before counts return,
counts distinguish zero from failure, and negative access tests pass.
Record evidence in tracker.md. Retry with temporary directories as needed.

## Idempotence and recovery

All operations are reads. Revert the implementation on its branch to undo
the change. No data migration or cleanup of production runs is needed.

## Outcomes & Retrospective

Local implementation and review complete. See the final outcome below.

## Transport comparison update (2026-12-19 18:42 UTC)

- Progress: compared four transports locally at the operator's request.
- Discovery: a production batch has 170 run directories. The initial page
  can contain 100 directories, as recorded in ../../tracker.md.
- Decision pending: prefer streamed records in one follow-up given the
  measured early results. Revisit the draft contract before implementation.
- Outcome: the proxy experiment supports independent updates. Application
  and production performance remain unverified.

## Streaming implementation revision

2026-12-19 18:52 UTC. Operator selected a single NDJSON stream after the
transport experiment. Replace the buffered JSON step above with streaming
complete records as counts finish. Test three active scans per worker
across simultaneous requests, cancellation, early browser updates through
Caddy and the 100-row batch page. Scope is local implementation and review.

## Final outcome and retrospective

2026-12-19 UTC. The completed change uses one streamed response and a
dedicated count pool. The proxy trial exposed that a successful write
did not prove the client remained connected. Checking disconnect before
refill corrected the 100-folder trial. The shared per-process limit leaves
primary navigation available during a stalled count. Both reviews passed
after correcting hidden-entry handling and selecting authority by matched
route. See ../../tracker.md for commands, results and full-suite limitations.
No production rollout took place.
