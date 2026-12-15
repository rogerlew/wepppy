# Armored Bare execution decision

Draft AB-01, 2026-12-15 UTC. Starting revision 9ca4b4600d763f313dff295b2256eb909b25e6bb. This is an intended enhancement. The operator requested execution after the validation and visibility design work. No existing implementation violates the proposal. See the operator decision below. Independent review is recorded in [the review disposition](20261215_contract_reviews.md).

## Interfaces and compatibility

The [domain proposal](../../../ui-docs/contracts/armored-bare.md) owns the delta. The [controller conventions](../../../ui-docs/controller-contract.md), [NoDb concurrency](../../../schemas/nodb-persistence-concurrency-contract.md), [RQ responses](../../../schemas/rq-response-contract.md), [CSRF](../../../schemas/weppcloud-csrf-contract.md) and [single input contract](../../../schemas/single-user-defined-inputs-contract.md) continue to govern the existing Soils form and build endpoint. Use the Advanced options checkbox pattern in soil_pure.htm. Preserve existing fields and defaults. No new endpoints, locks outside existing authorities, client assertions of locale, or queue topology.

A missing visibility flag or saved preference defaults independently to false. Read-only users and older clients retain existing state. Only a new run seeds its preference from its preset. A config refresh may change visibility without resetting that preference. Invalid booleans must produce diagnostics. Reject explicit unsupported submissions before changes. A failed enqueue must preserve preference and freshness. Observe the checkbox on reload and inspect admission, restoration and worker behavior. A stale submission cannot override a newer selection. Test absent, blank, structured, repeated, populated, malformed, ineligible, batch and legacy inputs.

## Model boundaries

The [soil source](../../../schemas/soil-data-source-provenance-contract.md), [rock fractions](../../../schemas/rock-fragment-representation-contract.md), [soil boundary](../../../schemas/soil-horizon-boundary-contract.md), [mapping](../../../schemas/disturbed-mofe-mapping-contract.md), [management artifacts](../../../schemas/mofe-management-artifact-contract.md), [treatment lookup](../../../schemas/disturbed-treatment-soil-lookup-contract.md) and [OFE identity](../../../schemas/mofe-input-identity-contract.md) remain authoritative. No changes to those shared invariants. Preserve existing keys and user-owned inputs. A release-specific evidence table can use the validated national survey without any changes to soil-data-access. Match original MUKEY, actual COKEY, validated sidecar and source identity. Avoid borrowed soils and stale releases. Report unsupported sources separately. Automatic use requires an explicit approved pilot decision.

For any model work verify the four prior shrub records, Blackwood and mixed controls, old selections and edits, per-segment support, missing and conflicting evidence, on/off reversal, file identity and measured output changes. Inspect actual .man, .sol, PMET, prepared runs and model results. The active build result must be distinguished from the requested preference. No data migration, inference from filenames, new service, dependency or alteration of unrelated managements is authorized.

## Security and acceptance

Authenticated request changes require by-surface review. Keep run authorization, payload validation, locking, upload rules and response authority intact. The server decides eligibility. Use only run-owned data and packaged evidence. Reject attempt to supply a visibility override. The implementation cannot rely on hidden form fields for authorization. Capture direct boundary tests, residual limits and review dispositions before claiming acceptance.

## Operator decision and precise delta

2026-12-15 21:36 UTC. The operator approved “Full opt-in pilot with two review agents, including maps, detection, Disturbed and Soils controls” and “Use 90% initial cover, lower Kr by 90%, retain Bare conductivity”. This supersedes the draft's open scope. [ADR-0178](../../../adrs/ADR-0178-armored-bare-pilot.md) and [the pilot contract](../../../ui-docs/contracts/armored-bare.md#pilot-evidence-and-state) specify the intended change. The new behavior is owned by this domain. No existing shared contract is relaxed.

Implement the two false-by-default config keys and property, additive Soils saved preference and outcome, automatic origin tracking in Landuse, Disturbed reconciliation for single and multiple OFEs, the 16 maps, management template and texture lookups. Bind the build-soils POST and worker to the accepted choice, existing soil mode and source, preserving rollback. Keep queue edges intact. Exercise checked, unchecked, omitted, hidden, mode transitions, rejected, failed and repeated cases, actual file and class readback, off equivalence, control sites and conditional model output. Treat the public route and worker boundary as high impact and complete dedicated security review. No enabling of existing presets, soil service changes, native model changes, publication or deployment.

## Additional operator direction and review response

At 21:37 UTC the operator specified very low erosion with limited plant transpiration. Separate initial ground protection from canopy and leaf area. Verify modeled plant transpiration, delivery and water balances on H547. Do not impose a sediment cap. The operator-selected initial cover, Kr and conductivity remain unchanged.

The supported inputs and project records sections now cover ordinary Single versus mapped selections, unavailable and absent sources, prior default vs custom lookup handling, global edit rollback and removal of Disturbed, plus archived records and failures. Check explicit and implicit inputs before mutation and compare source data again before publication.
