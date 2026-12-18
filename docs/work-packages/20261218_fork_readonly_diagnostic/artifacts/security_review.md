# Security review of fork diagnostics

Independent security reviewer, 2026-12-18 17:27 UTC. Reviewed the
[checkpoint](20261218_contract_decision.md) at 22908802a and candidate
changes to safe_traceback, project_rq, job_info and the fork console.
High impact because credential handling and public diagnostics change.

## Findings and disposition

SEC-01, medium, resolved. A FileNotFoundError after opening an optional
token could be mistaken for an absent file. The reviewer demonstrated
unfiltered synthetic content by injecting an fstat failure. Restrict the
missing-file handler to open. An added regression and independent synthetic
replay confirm descriptor and null-device lookup errors fail closed.

The opened descriptor must identify the null character device for the
optional Discord package file. Absent and disabled states work, empty regular
and malformed tokens fail closed, real credentials remain redacted. Other
sources do not gain the exemption. Job information uses fixed directory
labels and an opaque ID. Unknown paths, raw exception text and arbitrary
identifiers are excluded. The browser renders text. Publication retains path
masking. No access, queue, mount, lock or secret deployment changes.

## Outcome

No remaining medium or high findings. Local verification only.
See [correctness review](correctness_review.md) and [tracker](../tracker.md).
