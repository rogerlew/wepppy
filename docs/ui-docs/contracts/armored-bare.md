# Armored Bare in Soils

**Proposed, 15 December 2026. Validation and contract only.** No production conformance, scientific adoption or deployment is claimed. The operator requested the control and configurable default. The key, compatibility policy, eligibility safeguards and copy below are proposed for review. The classifier and parameter values remain experimental.

## User decision

For a run with Disturbed enabled, place **Use Armored Bare on exposed rock** in **Soils → Advanced options**. Keep the existing land-use and soil builder choices. No second checkbox, numeric thresholds or new permissions. Use the standard labeled keyboard-accessible checkbox, with help and status associated with it.

> When you rebuild soils, apply Armored Bare where bare land overlaps confirmed SSURGO rock outcrop. Forest, shrub and your manual changes stay in place. Turn this off and rebuild to remove automatic assignments.

With Disturbed absent, omit the option entirely. With Disturbed present but an incompatible source or mode, show it disabled with the reason and retain the saved preference. Example wording is “Armored Bare requires gridded SSURGO soils and mapped land cover.” Read-only users can inspect the saved preference and last result without changing either. Respect the [controller contract](../controller-contract.md) and [single user-defined inputs](../../schemas/single-user-defined-inputs-contract.md). Enabling the option cannot enable a mod, change a builder or expand source authority.

## Default, saved preference and effective state

Use the Soils configuration and a run-scoped Soils boolean named `armored_bare_enabled`. A config may set either value. This example enables the option for a new Disturbed project.

```ini
[soils]
armored_bare_enabled = true
```

| State | Requested behavior |
| --- | --- |
| New Disturbed project, key omitted | Initialize off to preserve current behavior |
| New Disturbed project, key set | Initialize once from the explicit boolean, including false |
| Existing project with saved value | Use that value even if the preset later changes or the config is refreshed |
| Existing project missing the field | Treat as off, even under a newly enabled preset. No mutation on read |
| New project without Disturbed | Inactive. A config value cannot activate the feature |
| Existing saved preference temporarily unsupported | Retain it but do not apply it. Restore it when compatible |
| Invalid config or corrupt persisted value | Give a specific configuration or state diagnostic before applying changes. Never coerce arbitrary text to true |

A config default seeds new projects. An explicit run choice survives reloads, rebuilds, forks of saved state and preset edits. Distinguish the saved preference from eligibility and from the last successful build. An unchecked box must override an enabled default. A checkbox edit alone does not change an artifact.

## Submission and rebuild

Use the existing authenticated POST to `/rq-engine/api/runs/{runid}/{config}/build-soils`. The controller submits one explicit `armored_bare_enabled=true` or `armored_bare_enabled=false` when editable. Omit disabled and hidden controls. Preserve current encodings, session and CSRF handling, run authorization, upload semantics and the [RQ response contract](../../schemas/rq-response-contract.md). Preserve batch input-only behavior.

An omitted field preserves the initialized or saved preference for old clients. Use the shared scalar boolean parser for the normal form and JSON encodings. Reject blank, null, unknown tokens, objects, arrays and conflicting repeated fields with the canonical 400 validation response before mutation or enqueue. Reject a supplied field for an ineligible run or mode before mutation. Evaluate the effective requested mode under server authority. An omitted preference on an incompatible build is inactive and cannot block that build.

Persist accepted input under the [NoDb concurrency contract](../../schemas/nodb-persistence-concurrency-contract.md). Bind work to the admitted preference and source state. Reject pre-admission failure without changing preferences or freshness. A failed enqueue restores the prior preference and freshness for this change. A worker failure after admission leaves the requested preference distinguishable from the last successful result. A late job must never publish stale assignments over a newer edit. On lost responses reconcile from saved state and job status before claiming success.

## Assignment boundary

When off, preserve the established generation path. Turning off after a successful assignment restores the current underlying choices on rebuild. Preserve intervening manual edits and other valid remaps. Do not infer original land use from a generated Armored Bare class, or soil identity from a processed filename. Reevaluate when either input changes. Mark dependent results stale until consistent outputs have been rebuilt.

When on, evaluate after eligible source soil and land-use inputs are known, before generating modified soils and managements. Burn severity is optional. Keep both the source and effective assignments. Only automatically mapped natural bare land is eligible. In the US Disturbed NLCD mapping verify both class 31 and bare semantics. Never use a numeric ID alone across mappings. Preserve forest, shrub, grass, water, roads, developed land, channels, explicit changes, user-supplied inputs, fire and treatment decisions. Preserve the [Disturbed mapping](../../schemas/disturbed-mofe-mapping-contract.md), [treatment lookup](../../schemas/disturbed-treatment-soil-lookup-contract.md) and [OFE identity](../../schemas/mofe-input-identity-contract.md) rules.

Use the original spatial SSURGO map unit and release-consistent evidence under the [soil source contract](../../schemas/soil-data-source-provenance-contract.md). Never transfer evidence from a borrowed soil, substituted profile, STATSGO, another release or a different component. Keep the ordinary valid-soil prerequisite. A default water or urban soil with no selected component is ineligible. Require the generated base soil’s selected component key to match the qualifying original component. A map unit can produce a valid soil from a small inclusion. Verify the generated file and provenance before accepting a match. An unsupported projection, missing optional evidence, incomplete composition, conflicting cover or uncertain footprint leaves the assignment unchanged with an explicit reason. A malformed response, wrong release, failed required lookup or missing required management/soil pairing must follow existing failure contracts. Never reinterpret a failed lookup as an empty survey.

The decision unit is a hillslope or an overland flow element (OFE). Count co-located bare and supported rock cells on the same valid aligned footprint. Independent dominant labels do not establish overlap. Never project a hillslope assignment onto a segment with unknown support. With no qualifying cells, continue the normal build and report zero matches. With insufficient evidence, report what was skipped separately. An eligible map unit is only a candidate. Automatic conversion requires an accepted scientific rule for footprint support, soil compatibility, management and erosion parameters. No percentage threshold, class ID or conductivity value is adopted here. Preserve the [rock representation contract](../../schemas/rock-fragment-representation-contract.md).

## Results and acceptance

On rebuild distinguish requested, pending, failed, inactive and applied states. Report changed count and area, unchanged counts by reason and the evidence release. Retain original and effective keys, source MUKEY, component shares, evidence and overlap counts, assignment origin and decision reason for audit. A successful job or a checked box alone cannot demonstrate application.

Before implementation acceptance, exercise omitted, false and true defaults, both override directions, old projects and clients, absent and disabled mods, incompatible modes, read-only state, edits, repeated builds, concurrent changes and failure recovery. Exercise valid zero matches, partial source data, malformed values and a source mismatch. Verify browser reload, saved state, RQ admission and worker behavior. Read back management and soil summaries, area accounting, generated management, soil and PMET inputs including prepared wepp/runs files. Check the corresponding model outputs and unchanged controls. Compare on → off with a clean off build from the same current sources. Verify mixed segments and manual edits survive. Preserve unrelated defaults and project data.

The [validation package](../../work-packages/20261215_armored_bare_validation/package.md) records survey counterexamples. A future production change requires the contract-first checkpoint, independent reviews and a parameterization decision before adoption.
