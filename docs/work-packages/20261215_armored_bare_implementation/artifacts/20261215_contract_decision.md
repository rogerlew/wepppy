# Armored Bare execution decision

Draft AB-01, 2026-12-15 UTC. Starting revision 9ca4b4600d763f313dff295b2256eb909b25e6bb. This is an intended enhancement. The operator requested execution after the validation and visibility design work. No existing implementation violates the proposal. Runtime scope, scientific decision and independent review are pending.

## Interfaces and compatibility

The [domain proposal](../../../ui-docs/contracts/armored-bare.md) owns the delta. The [controller conventions](../../../ui-docs/controller-contract.md), [NoDb concurrency](../../../schemas/nodb-persistence-concurrency-contract.md), [RQ responses](../../../schemas/rq-response-contract.md), [CSRF](../../../schemas/weppcloud-csrf-contract.md) and [single input contract](../../../schemas/single-user-defined-inputs-contract.md) continue to govern the existing Soils form and build endpoint. Use the Advanced options checkbox pattern in soil_pure.htm. Preserve existing fields and defaults. No new endpoints, locks outside existing authorities, client assertions of locale, or queue topology.

A missing visibility flag or saved preference defaults independently to false. Read-only users and older clients retain existing state. Only a new run seeds its preference from its preset. A config refresh may change visibility without resetting that preference. Invalid booleans must produce diagnostics. Reject explicit unsupported submissions before changes. A failed enqueue must preserve preference and freshness. Observe the checkbox on reload and inspect admission, restoration and worker behavior. A stale submission cannot override a newer selection. Test absent, blank, structured, repeated, populated, malformed, ineligible, batch and legacy inputs.

## Model boundaries

The [soil source](../../../schemas/soil-data-source-provenance-contract.md), [rock fractions](../../../schemas/rock-fragment-representation-contract.md), [soil boundary](../../../schemas/soil-horizon-boundary-contract.md), [mapping](../../../schemas/disturbed-mofe-mapping-contract.md), [management artifacts](../../../schemas/mofe-management-artifact-contract.md), [treatment lookup](../../../schemas/disturbed-treatment-soil-lookup-contract.md) and [OFE identity](../../../schemas/mofe-input-identity-contract.md) remain authoritative. No changes to those shared invariants. Preserve existing keys and user-owned inputs. A release-specific evidence table can use the validated national survey without any changes to soil-data-access. Match original MUKEY, actual COKEY, validated sidecar and source identity. Avoid borrowed soils and stale releases. Report unsupported sources separately. Automatic use requires an explicit approved pilot decision.

For any model work verify the four prior shrub records, Blackwood and mixed controls, old selections and edits, per-segment support, missing and conflicting evidence, on/off reversal, file identity and measured output changes. Inspect actual .man, .sol, PMET, prepared runs and model results. The active build result must be distinguished from the requested preference. No data migration, inference from filenames, new service, dependency or alteration of unrelated managements is authorized.

## Security and acceptance

Authenticated request changes require by-surface review. Keep run authorization, payload validation, locking, upload rules and response authority intact. The server decides eligibility. Use only run-owned data and packaged evidence. Reject attempt to supply a visibility override. The implementation cannot rely on hidden form fields for authorization. Capture direct boundary tests, residual limits and review dispositions before claiming acceptance.
