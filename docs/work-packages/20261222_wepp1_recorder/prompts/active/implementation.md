# Stop ordinary recording on wepp1

## Purpose and context

Keep project traffic off the recorder unless explicit capture is enabled. The recorder wraps WCHttp, the browser request helper. Flask accepts event batches and writes each event to a per-project file. The assembler optionally makes test drafts.

## Progress

- [x] 2026-12-23 00:32 UTC. Trace the browser, route, writer and playback paths.
- [ ] Review and commit the contract, implement and verify both modes.

## Surprises & Discoveries

Turning off the assembler alone still writes every event. The web container and the playback container have different data mounts on wepp1.

## Decision Log

2026-12-23 UTC. Scope the default to the wepp1 Compose override. Keep explicit capture and handle stale clients server-side. The operator wants to remove production overhead without retiring playback.

## Plan of work and validation

From the repository root, first record two independent reviews of the recorder specification and commit the contract checkpoint. Then add tests for the page, browser helper and recorder route. Wire the deployment default through Flask to the browser before the bundle and to the receipt path in wepppy/weppcloud/routes/recorder_bp.py. Verify the existing controller bundle with wctl run-npm lint and wctl run-npm test. Use wctl run-pytest on tests/profile_recorder and the affected WEPPcloud routes, then run the broad check. Expect no new JSONL records or recorder fetches on normal pages and valid capture on explicit profiles. Document tests and rollout checks in docs/infrastructure/weppcloud-tuning. Repeating tests uses disposable files. To restore automatic capture, revert the wepp1 setting in a reviewed release. No data migration is needed.

## Outcomes & Retrospective

Contract pending review. A local check cannot establish production latency changes.
