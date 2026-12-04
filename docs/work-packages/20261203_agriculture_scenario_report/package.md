# Agriculture scenario comparison report

Closed locally 2026-12-04 UTC. Implemented in `24a6298b1` with malformed-request handling completed in `d6be0f0db`. The audience is a grower or adviser comparing completed Palouse Agriculture scenarios. The project owner sets a shared nitrogen price and project readers can compare fertilizer savings alongside modeled runoff, sediment and six nutrient pathways. The [report specification](../../schemas/agriculture-scenario-report.md) governs the user-visible behavior.

## Deliverables and limits

Implement the report in existing Omni results, the additive parent WEPP-WQ NoDb property, Unitizer support for USD per unit mass, and the report help. Reuse WEPPcloud report routes, templates, project authority, scenario catalogs and local artifact readers. The complexity budget covers an application change within the existing stack. Extra services, background jobs, market feeds and simulation changes are outside scope.

## Acceptance and review

Require independent numerical reconciliation with executed schedules, modeled areas and annual outputs, a round trip through the actual parent NoDb, and browser and print checks on real Palouse results. Verify the 45/90 wheat example separately if the supplied Forest run has different treatments. Capture implementation evidence in the [correctness review](artifacts/20261204_correctness_review.md). Security impact is high because a public-readable report introduces a parent project write. Require a [dedicated security review](artifacts/20261204_security_review.md) of authorization, child scope and protected writes. Close medium and high findings before implementation closeout. The implementation owner maintains the [ExecPlan](prompts/completed/implementation.md) and [tracker](tracker.md).
