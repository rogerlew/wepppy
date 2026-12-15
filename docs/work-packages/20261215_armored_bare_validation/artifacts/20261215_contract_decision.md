# Proposed Armored Bare control decision

Prepared 15 December 2026 UTC at WEPPpy 2df8d289ac266d9ada1ab1c3c1f34aa3dff24f37. The operator requested a Disturbed-only advanced Soils switch and configurable defaults, then chose “Validate and write the contract first.” This is a contract proposal for a new capability. The operator has not selected the final classifier, parameters or implementation. No existing behavior is classified as a contract violation.

## Requested behavior and proposed details

The [proposed contract](../../../ui-docs/contracts/armored-bare.md) defines placement and scope under User decision, config and persistence under Default, saved preference and effective state, and request, rebuild, eligibility and verification under the remaining sections. One project choice and an initial preset value allow configuration-specific opt-in and reversible changes. Defaulting all projects on would change existing model inputs. Interpreting omission as false would erase an explicit choice on requests from older clients. Both would confound comparison with archived runs.

Keep existing project keys, assignments, outputs, defaults and source authority intact when off. Future additive state needs a compatibility review before writing. Existing project absence means off. Prefer a single saved Soils value over conflicting flags on Soils and Disturbed. The setting applies at rebuild. A completed soil job alone cannot prove that the downstream file uses the intended management or component.

## Applicable contracts and touchpoints

The [controller contract](../../../ui-docs/controller-contract.md), [single-input exceptions](../../../schemas/single-user-defined-inputs-contract.md), [CSRF contract](../../../schemas/weppcloud-csrf-contract.md), [RQ responses](../../../schemas/rq-response-contract.md) and [NoDb rules](../../../schemas/nodb-persistence-concurrency-contract.md) retain their authority. The proposal is additive to [source provenance](../../../schemas/soil-data-source-provenance-contract.md), [rock representation](../../../schemas/rock-fragment-representation-contract.md), [Disturbed mapping](../../../schemas/disturbed-mofe-mapping-contract.md), [treatment lookup](../../../schemas/disturbed-treatment-soil-lookup-contract.md), [MOFE management](../../../schemas/mofe-management-artifact-contract.md) and [input identity](../../../schemas/mofe-input-identity-contract.md). Any query or cache schema amendment needs review in both repositories.

The existing Advanced options card is in wepppy/weppcloud/templates/controls/soil_pure.htm. Check explicit checkbox submission in wepppy/weppcloud/controllers_js/soil.js. Review admission and batch behavior in wepppy/microservices/rq_engine/soils_routes.py. Preserve the difference between initialization and legacy hydration in wepppy/nodb/core/soils.py. Keep remapping independent of burn-severity availability in wepppy/nodb/mods/disturbed/disturbed.py. Reconcile management inputs in wepppy/nodb/core/wepp_prep_service.py. These are future verification points.

## Review boundary

The research changes no runtime security surface. A future authenticated input would require server-side run, role, mod and builder checks, strict boolean validation and protection from stale writes. The acceptance matrix in the contract covers normal, missing, legacy, malformed, read-only and failed states. Exercise the real admission, queue, persistence, generated inputs and model boundary before a production claim.

No normative pre-implementation checkpoint is claimed. The [contract-first standard](../../../standards/contract-first-change-standard.md) requires explicit adoption and two independent read-only reviews with disposition before a future implementation. The [parameterization standard](../../../standards/parameterization-adr-standard.md) applies to a rule or default that changes generated model inputs. The study selects no such change.
