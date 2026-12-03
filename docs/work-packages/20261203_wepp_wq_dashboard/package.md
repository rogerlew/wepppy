# WEPP-WQ dashboard results

Specification approved on 2026-12-03 UTC. Implementation and targeted validation completed locally. Project readers need a hillslope map and comparable Agriculture scenario results without decoding daily chemistry themselves. The first release targets a year and nutrient pathway on the map and in Omni Scenarios. The public and team read paths are part of acceptance.

[Approved behavior and measure definitions](../../ui-docs/contracts/gl-dashboard-wepp-wq.md) · [Implementation plan](prompts/active/implementation.md) · [Tracker](tracker.md) · [Review disposition](artifacts/20261203_package_review.md)

The complexity budget is existing GL controls, chart renderer and read-only Query Engine aggregation. Reuse published Parquet, existing project read checks and scenario geometry. Implementation security triage is high under the file/path handling rule because Query Engine verifies the selected physical source. The [dedicated security review](artifacts/20261203_security_review.md) records acceptance of the read boundary. The [correctness review](artifacts/20261203_correctness_review.md) records numeric verification, keyboard checks and comparison coverage.
