# Keep projects accessible when a saved soil setting fails

The operator reported a run-page 500 on drippy-fleabag and requested a project repair, a durable fix and a governance directive. Restore project access, preserve custom soil values across reloads, and keep invalid input out of soil builds. See the [tracker](tracker.md) and [decision](artifacts/20261215_contract_decision.md).

Security impact is low. Only known numeric fields reach the editor. Keep authentication, authorization, read-only behavior and mutation validation unchanged. No dedicated security artifact required. Complexity budget is one Soils compatibility fix, one local presentation boundary and their tests and documentation. No new storage, parameters, service or migration job.
