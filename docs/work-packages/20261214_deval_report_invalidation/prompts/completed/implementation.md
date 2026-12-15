# Invalidate stale Deval HTML on report access

## Purpose

Opening Deval in the Details after a WEPP rerun should build a report for the
latest inputs once. Reopening it should immediately return that HTML.

## Progress

- [x] 2026-12-15 01:06 UTC. Compared report and model output timestamps and traced both cache checks.
- [x] 2026-12-15 01:07 UTC. Committed the reviewed decision as cfe3cabf9.
- [x] 2026-12-15 01:13 UTC. Reproduced the stale response, implemented the guard and verified the rendered bytes. All 119 focused tests passed.

## Surprises & Discoveries

A saved HTML file bypasses both the Flask enqueue and the one-shot R render.
The catalog can refresh successfully while this independent file stays stale.

## Decision Log

2026-12-15. Check actual report inputs under the active project or scenario.
Force the existing renderer on a miss. Avoid deleting a working artifact or
rerendering on unrelated catalog changes. Bind the first publication to a
generation record before dispatch and compare a reconciled Kubernetes
result to the original inputs after the Job reaches a terminal state.

## Plan of Work

Work from the repository root. Follow docs/schemas/weppcloudr-render-execution-contract.md.
Add filesystem regression cases in tests/weppcloud/routes/test_deval_loading.py
and tests/rq/test_weppcloudr_rq.py. Update wepppy/weppcloud/routes/weppcloudr.py
and wepppy/rq/weppcloudr_rq.py to check report freshness across the queue
and verify the HTML against the inputs observed when rendering started.

## Concrete Steps and Validation

Run wctl run-pytest against those two files and tests/rq/test_weppcloudr_backends.py,
then run wctl run-pytest tests --maxfail=1. Reproduce an old report with a
newer interchange table in a disposable run. Expect a loading response and
one forced render, then read the replaced HTML and confirm a hit on reopen.
Check the worker refuses to certify a report if results change during rendering.

## Idempotence and Recovery

Repeat with a new temporary run. Manual ?no-cache remains available.
Reverting the code leaves ordinary HTML at the same path. No production
project changes or deployment are part of this task.

## Outcomes & Retrospective

Verified locally using a disposable RQ job and the Docker renderer. The broad suite stopped on the existing PRISM cli_revision signature mismatch. See the [review](../../artifacts/20261215_correctness_review.md) for evidence and limitations.
