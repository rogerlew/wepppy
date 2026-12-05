# Configured map overlays

Status: design review, implementation pending. Owners: NoDb, WEPPcloud run map and GL dashboard maintainers. Initial consumer: Palouse Agriculture.

Deliver a config-only way to add any number of supported reference tile layers to newly created projects. Each has its own visibility, attribution and categorical legend. The two project maps share a snapshot and retain their native controls. Existing projects require no backfill.

- [Normative configuration and UX](../../ui-docs/contracts/configured-map-overlays.md)
- [Architecture and executable milestones](prompts/active/implementation.md)
- [Tracker](tracker.md)
- [Contract checkpoint](artifacts/20261204_contract_decision.md)
- [Design reviews and dispositions](artifacts/20261204_correctness_review.md)

Complexity budget: existing NoDb persistence, two route contexts and deck.gl. One shared browser tile builder and thin surface adapters. No new dependencies, jobs, network services or database. Escalation requires evidence that this design misses an acceptance condition and its operational cost.

Security impact is high under the external egress rule. The [dedicated security review](artifacts/20261204_security_review.md) records the design findings and runtime checks due at closeout.

Exit when fresh projects produce equivalent ordered payloads and both maps pass the contract acceptance matrix, including CAF imagery, two simultaneous overlays, adverse inputs and failed-source isolation. Record validation environment and revision, update user/developer documentation and tracker, then archive the plan.
