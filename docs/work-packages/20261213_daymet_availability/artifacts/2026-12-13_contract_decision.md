# Daymet climate status decision

At b1b76c2fc9c08249914064540bbcaeecca403446 a Forest climate build waited on a connection to ORNL without a client timeout. The operator approved a generous timeout and an explicit unavailability message and authorized scoped testing, integration and rollout. Forest is the inferred target from the preceding incident and deployment.

The Daymet section in docs/schemas/rq-response-contract.md defines the change. Successful requests and transient recovery retain their existing data path. Exhausted transport and service failures should produce a run-scoped message suitable for display. Rejected inputs and malformed data remain distinct. This adds no status field, dependency or access privilege. Test with deterministic timeout, connection and HTTP responses, verify the climate status channel and retain the normal failure signal. Implementation pending.

Two independent read-only reviewers accepted the timeout and status semantics. Review clarified the inferred deployment target and pending conformance, requested a stale-response regression, and confirmed that the existing job ID prefix and fixed local message preserve status correlation and privacy.

The operator observed a seven-minute failed job and explicitly requested UI feedback for each attempt. The accepted progress amendment includes start, outcome, retry timing, and per-request identification during concurrent downloads. No new stream or polling API is required.

Both independent reviewers accepted the amendment. Use ordinary progress entries with a stable request ordinal, verify event order and spawned-worker propagation, and preserve the existing terminal exception signal.
