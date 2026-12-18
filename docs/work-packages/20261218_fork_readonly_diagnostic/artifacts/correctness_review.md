# Correctness and user experience review of fork diagnostics

Independent reviewer, December 18, 2026 17:29 UTC, checkpoint 22908802a plus
working changes. [Contract matrix](20261218_contract_decision.md).
[Security findings](security_review.md).

## Outcome and coverage

The owner needs the affected directory and recovery action. The guard failure
retains EROFS, emits the existing failed signal and outcome, and does not
start the copy. Source, destination, separate coordination directory, unknown
root and untrusted filenames have explicit tests. Writable and supported
legacy cases retain existing behavior. Copy failures and EACCES stay generic.
Both polling projections carry the same controlled error and ID on failure.
The disabled token, absent, empty, malformed and populated credential
cases are covered. Other legacy archive and restore limitations remain.

The reviewer confirmed the 319-test result including read-only /sys, real
Redis metadata and publication, and null-device reads. The integration test
manually sets failed status. The DOM test uses actual controlBase handling,
checks hostile markup remains text and clears the message on resubmission.
The low-priority request for a generic poll failure regression was implemented.

## Limits

No high or medium correctness findings. No model artifacts change. Local
Chromium exercised the rendered control with synthetic HTTP responses.
These checks do not establish deployment or an end-to-end production fork.
