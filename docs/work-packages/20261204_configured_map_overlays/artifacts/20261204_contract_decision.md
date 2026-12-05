# Configured overlays contract decision

2026-12-05 00:49 UTC. Starting revision: `128bce1f6fcc71e07dc9eb0f771b5450f1db0991`. New capability, proposed design, implementation pending.

The operator requested config-defined reference overlays on the runs page and GL dashboard, support for more than one layer and legends, and explicitly scoped project snapshots to new projects. This turn authorizes specification, planning and review. Detailed config syntax, CAF initially off, checkbox and legend ordering are design decisions for operator review.

The [overlay contract](../../../ui-docs/contracts/configured-map-overlays.md) defines the additive config, normalized snapshot, display and error behavior. The [Palouse spec](../../../schemas/palouse-agriculture-mvp.md#geographic-boundary) identifies its first consumer. The [project-owned config contract](../../../schemas/project-owned-config-contract.md) and [creation policy](../../../schemas/project-creation-policy.md) govern serialization, preset authority and request errors. Existing [NoDb persistence](../../../schemas/nodb-persistence-concurrency-contract.md), [controller conventions](../../../ui-docs/controller-contract.md) and [basemap interactions](../../../ui-docs/contracts/forest-service-basemap-contract.md) apply. Project-local snapshots avoid preset drift, and shared tile rendering preserves parity without new infrastructure. Missing fields read as empty. Display context has no effect on model inputs. Security and regression evidence are specified in the package and milestones. Record design acceptance and the standalone checkpoint revision before implementation.

2026-12-05 UTC — Operator approved implementation of reviewed design at 1060fc672, merged through #787. Scope is new projects only. No backport.
