# Recorder contract decision

Base 24ac1d752039ffba1315c22fdefde8b71e222b72. On 2026-12-22 Pacific the operator accepted disabling routine recording after the proposal to preserve deliberate test capture and playback and asked for tuning documentation. This is a change to background recording policy, not a claim to fix 502s.

Amend wepppy/profile_recorder/PROFILE_TEST_ENGINE_SPEC.md (Recording policy) and docs/ui-docs/controller-contract.md (Optional profile recording). Preserve docs/schemas/request-payload-contract.md, docs/schemas/weppcloud-csrf-contract.md, docs/schemas/nodb-persistence-concurrency-contract.md, docs/schemas/rq-response-contract.md and ADR-0044. No new permissions, fields, queues or response formats. Security impact is low. Capture still requires authorization and sanitization. Historical artifacts remain restricted.

On wepp1 skip the interceptor for ordinary projects and ignore valid stale submissions after existing checks. Only a literal true assembler setting opts a project in. Reject malformed submissions as before. Test absent, empty, false, malformed and true run settings, other deployments, generated bundle behavior, real file readback, CSRF rejection and the existing replay suite. Lost retrospective browser timing is a known tradeoff. Scope excludes deployment and replacement diagnostics.

## Independent reviews

2026-12-23 00:33 UTC. Independent read-only reviewers recorder_contract and recorder_compat approved with the same clarification. Accepted both. With automatic recording off, bind event destinations to the authorized run, even if an enabled run submits a conflicting runId or run_id. Verify no writes to the other project. Leave capture off if Ron is unavailable. Updated the playbook as requested. No outstanding findings.
