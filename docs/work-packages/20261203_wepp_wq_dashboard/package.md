# WEPP-WQ dashboard results

Specification approved on 2026-12-03 UTC. Implementation is planned. Project readers need a hillslope map and comparable Agriculture scenario results without decoding daily chemistry themselves. The first release targets a year and nutrient pathway on the map and in Omni Scenarios. The public and team read paths are part of acceptance.

[Approved behavior and measure definitions](../../ui-docs/contracts/gl-dashboard-wepp-wq.md) · [Implementation plan](prompts/active/implementation.md) · [Tracker](tracker.md) · [Review disposition](artifacts/20261203_package_review.md)

The complexity budget is existing GL controls, chart renderer and read-only Query Engine aggregation. Reuse published Parquet, existing project read checks and scenario geometry. Security impact is low for reusing those boundaries. Check public, team and denied access end to end. Reassess and obtain dedicated review if implementation changes access enforcement. Close after artifact-to-browser numeric verification, keyboard checks, comparison coverage and correctness review.
