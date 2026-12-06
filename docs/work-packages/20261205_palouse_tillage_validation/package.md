# Validate Palouse Agriculture tillage treatments

**Completed, 2026-12-06 UTC.** Deliver an opt-in production-workflow validation harness and a regional hillslope report. The [specification](../../schemas/palouse-tillage-validation.md) defines the 36 cases, ownership boundaries, required artifacts and interpretation. This package qualifies the presently available uniform-tillage rotation independently of sourcing the next rotation catalog. [Related rotation package](../20261205_palouse_rotation_redesign/package.md)

The implementation owner supplies isolated project fixtures, case orchestration, evidence checks and report generation. Production modules remain responsible for parameterization, run input preparation, execution and interchange. The interface owner decides whether findings warrant a parameterization review. Erin Brooks and Mariana Dobre are domain contacts for interpretation of regional coverage and model response.

**Exit criteria.** Demonstrate the ordinary production path for one case, run every valid catalog treatment in the declared matrix, verify consumed artifacts and report both expected orderings and reversals. Save a reproducible report and obtain independent implementation review. The earlier direct-deck prototype supplies fixture leads only. Its results cannot close an execution milestone.

**Complexity and security.** Use existing NoDb, WEPP/RQ, native and interchange services in a test workspace. Security impact is low. Use isolated disposable projects and the existing access model. No new service, endpoint, permission or production deployment is planned. A dedicated security review is unnecessary for this scope.

[Implementation plan](prompts/completed/implementation.md) · [Tracker and decisions](tracker.md) · [Planning review](artifacts/design-review.md)

[Regional qualification and evidence](artifacts/qualification/regional-20261206/README.md) · [Implementation review](artifacts/implementation-review.md)
