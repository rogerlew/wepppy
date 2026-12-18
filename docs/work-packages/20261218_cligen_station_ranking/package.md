# Mill Creek station selection

MC-01 covers accurate multi-factor ranking and persistent user choice. The operator requested a contract-first fix. Acceptance requires a deterministic Mill Creek ranking, preserved selection on refresh and no rebuild of existing runs. Security impact is high because public handlers render persisted station metadata. Dedicated security review required. Complexity budget is confined to existing CLIGEN, climate controller and list rendering paths, tests and documentation. No new dependencies or services.

See [decision](artifacts/20261218_contract_decision.md) and [tracker](tracker.md).

Implementation closed locally on 2026-12-18 UTC after [correctness](artifacts/20261218_correctness_review.md) and [security](artifacts/20261218_security_review.md) approval. The tracker records the broader test limitation. Production deployment and historical data repair are outside this package.
