# Native soil preparation for Forest-RS

29 December 2026. Opt-in producer. See the [bottom conductivity decision](../adrs/ADR-0194-forest-survey-bottom-conductivity.md).

## Selection and scope

Use the explicit project-owned [soils] producer setting forest_rs for generated SSURGO soils with the disturbed specialization, the released Forest-RS reader and V7778 soils. Missing setting retains the Python path. Preserve other producers, legacy configurations, user uploads and original database files. Fail explicitly on missing native code, unrecognized producer or unsupported combinations in the selected path. No automatic project upgrade, UI, release publication or change to water physics. Keep frost and KSFlag enabled in the dedicated preset. Resolve disturbed-rs explicitly before the generic disturbed map. Keep soil generation separate from management, slope and channel preparation.

## Boundaries

WEPPpy owns data acquisition, source identity, cache selection, policy and fallback orchestration, management matching, process lifecycle, task identities, paths, locks, publication and reports. Give wepppyo3.forest_soils bounded batches of values, generated base profiles and inspection requests. Release the GIL for native work. Do not spawn Python mutation workers around the native call. Never persist a native object or consult ambient settings. Return keyed values or an actionable error before publishing a failed batch. Validate identity, scope, capacity, finite values and resulting layer order at their owning boundaries.

Use the same selected SSURGO component and retained horizons, fallback decisions and hydraulic and erosion parameters as the generated V7778 path except for the survey bottom conductivity below. Preserve the source's whole-soil retention evidence separately from prepared compatibility inputs. Rosetta and existing scientific fallback estimators may supply missing properties. Preserve the 200 mm internal boundary and existing bottom rounding. Do not adjust model depth or porosity. Keep the current Forest executable on .sol. Produce self-contained, versioned YAML with named units and ordered OFEs. The operator selected Forest-RS resolution and compatibility export. Never claim prepared retention is survey whole-soil water. The installed runner continues to use the export until a paired release supports direct YAML.

### Native Rosetta estimates

Require `wepppyo3.forest_soils` API 1 with `ROSETTA_PTF_VERSION = "0.1.0"`.
The previous API 1 binary needs a Python retry. Reject it before building a project.
Send the ranked survey values once. Rust completes each eligible horizon before
testing its conductivity for a restrictive layer. This avoids a second batch
and Python calls for individual horizons. The wheel used by other WEPPpy
callers and the Rust kernel use the same published model version.

Use H2 for sand, silt and clay in mass percent when survey bulk density is
absent. H3 adds the survey bulk density in g/cm³. Never substitute the
profile's derived density when choosing the model. Keep measured conductivity
including zero. Convert predicted Ks from cm/day to µm/s by dividing by 8.64.
Keep the existing capped rock adjustment for surveyed water contents. Fill
missing field capacity and wilting point individually as fractions. If the
combined pair fails `0 ≤ WP ≤ FC ≤ 1`, replace both using the same prediction.
Retain the existing rosetta2 and rosetta3 receipt labels. A model input error
fails the batch. Horizon eligibility and geological classification are unchanged.


Use existing disturbed lookup and task identity for single and multiple OFEs. Apply literal and relative changes, surface conductivity, organic matter and density rules, erodibility, restrictive boundary and configured retention recomputation in existing order. Preserve source immutability, ordered stack, actual KSFlag and one summary per existing key. Respect current saturation, kslast, minimum depth, clipping and anisotropy order in final preparation. Keep the non-soil work of mixed workers.

## Forest-RS survey bottom conductivity

When generating the V7778 base, use the native selector's restriction index
to distinguish a mapped contact from a missing one. If the index is present,
convert its selected bed K from micrometers per second to mm/h by multiplying
by 3.6, including when K is zero. Otherwise write 0.10 mm/h. Keep the enabled
10,000 mm boundary and five-decimal serialization. This value seeds
`ofes[].bottom_boundary.conductivity_mm_h`. Specialization and explicit
preparation settings still take precedence. Do not infer or rescale the
conductivity on import, export or reload.

This policy applies only to new Forest-RS survey bases. Regenerate the
base, Disturbed profiles, stacks and run inputs to apply it to an existing
project. Existing YAML, uploaded soils, urban and water templates, legacy
SSURGO and agricultural generation keep their previous behavior.

## Compatibility

Keep Soils, SoilSummary and their Python import paths, string map keys, TOPAZ and WEPP identity translation, original and substituted maps, fallback evidence, SSURGO databases and bundled soilsdb lookup intact. Publish soils/soils.parquet through the existing NoDb writer, preserving row support, schema, nullable values, atomic replacement and catalog refresh. Rehydrate and verify the materialized outputs including prepared hillslopes. Keep legacy paths when the producer is absent. Do not silently drop a requested control.

The [Forest execution](forest-native-contract.md), [soil source](soil-data-source-provenance-contract.md), [retention](whole-soil-water-capacity-contract.md), [rock](rock-fragment-representation-contract.md), [boundary](soil-horizon-boundary-contract.md), [anisotropy](soil-anisotropy-contract.md), [mapping](disturbed-mofe-mapping-contract.md), [treatment](disturbed-treatment-soil-lookup-contract.md), [uploaded inputs](single-user-defined-inputs-contract.md) and [NoDb](nodb-persistence-concurrency-contract.md) contracts remain in force.

## Publication and compatibility details

Python retains base survey V7778 serialization and the shared generated boundary normalizer. Forest-RS owns final V7778 serialization. Preserve ordered source rows including masked and restrictive evidence, original source keys, source/data cache receipts, logs and existing provenance sidecars bound to the bytes actually published. Keep the current source, candidate, donor and all-invalid selection policies. A missing source record is distinct from a kernel failure. Propagate the latter. Reject marked experimental retention inputs before mutation. Preserve the mapped kslast evidence and per-OFE developed exemption, one terminal layer on an exact clip because the Forest reader rejects repeated depths and anisotropy classification after clipping. Follow [project configuration](project-owned-config-contract.md), [input identities](mofe-input-identity-contract.md), [saved controls](wepp-run-input-contract.md) and [mapped conductivity](kslast-map-contract.md).

Preflight explicit selection, availability, scope and binary capacity before clearing generated artifacts or resetting persistent maps. Validate all results in a mutation batch and their exact identities before publishing that batch. Reject traversal, duplicate, missing and unexpected keys. Native code receives no destination names. Keep the NoDb publication boundary, provenance and post-unlock summary refresh. Do not promise atomicity across unrelated filesystem and NoDb operations.

Store each prepared hillslope authoritative YAML input beside its actual run input as p<wepp_id>.soil.yaml. It follows the same project permissions, browse/download, retention, archive, restore and regeneration lifecycle as its sibling. Bind the derived export to the YAML digest. Regenerate derived files on preparation. Keep one source of settings. Job errors identify stage and affected key without secrets. Publication success requires the entire requested set and a readable corresponding summary. Failed or running work cannot impersonate a newly completed generation. Keep existing job status, run archive and restoration semantics.


## Operator amendment of 26 December 2026

Use wepp-forest-soil-v1. Keep the original normalized horizons, identity, erosion values and bottom boundary together on each OFE. WEPPpy may replace or remove its specialization object. Preserve actual class, matching lookup and texture, literal or multiplicative changes, optional organic matter removal and density with any paired Rosetta values. Store hillslope preparation controls separately. Provenance goes in comments or existing receipts. Never resolve by looking up a filename or external table in Forest. Omitted specialization means untreated. Editing twice starts from the same base. Stack the source plus selected object in segment order. Do not stack a previously baked treatment as a new base.

Forest-RS owns the only resolver. Split at 200 mm, apply erosion and surface conductivity, remove the first layer if requested, apply density, optional retention and bottom overrides, restore the break, apply run preparation in the order above, and validate the resulting profile through the Forest reader. Preserve the developed exemption. Reject conflicting resolved bottom boundaries across OFEs, unknown/duplicate keys, nonfinite values and incompatible versions. Reject an oversized export against the paired binary capacity. Test direct and exported simulation with the same full history.

Use a separately installed, versioned Forest-RS exporter in the application package, never a project-selected executable. No environment fallback, shell or project paths in the batch protocol. Pass ordered unique identities and YAML strings over standard input, validate the matching replies before publication. A missing helper or module is a preflight failure. Do not install a binary in the release tree during this investigation. Include YAML in transaction rollback and archived preparation. Keep the existing .sol summary, database and runners. Test missing and stale siblings, exact clipping, mixed use, prepared file reload and export failures.

Persist specialized and stacked inputs under soils/<existing-key>.soil.yaml. These are the preparation sources. A raw survey or explicit untouched template can enter once from its original V7778 file. Never reconstruct a treatment from an exported .sol. On full prep read the current source YAML even if its previous export is missing or stale. Regenerate both run siblings with saved preparation controls and reject missing required source YAML or invalid exports before replacing either run sibling. Prepared runs contain wepp/runs/p<ID>.soil.yaml and the derived p<ID>.sol. Direct YAML decks reference only YAML. Changes to project source apply on the next full prep.

On the released runner, no-prep admission still uses the admitted .sol checkout unchanged. For this producer require matching run YAML and a digest-bound compatibility export at admission. Reject missing or stale run siblings with instructions to prepare again. Never regenerate or mutate the checkout during no-prep. Leave existing .sol-only projects, no-prep and authorized edits under their original contract. Keep project-level sources outside this no-prep decision. See the [Forest admission contract](forest-native-contract.md).

## R9 qualification boundary

The [paired input job](../work-packages/20261226_forest_rs_soils/artifacts/r9.md)
uses a release-bound API 2 catalog and soil YAML v2 for admitted survey
profiles only. It retains a per-OFE evidence database, independent base and
derived specialization. Never convert fractional area or missing mineral
soil into V7778 for this route. Hold unresolved survey components. The
representative remains the largest eligible mineral soil even when a larger
ineligible component is recorded. Preserve those alternatives in the build
artifacts. Existing API 1 project behavior continues unchanged.

## Disturbed OSS qualification exception

The isolated [Disturbed OSS recipe](../schemas/disturbed-oss.md) governs
the optional creation-only selection and paired project artifacts. Keep
ordinary choices, jobs and stored projects unchanged. Implemented for local qualification.

### Offline continental inventory (R10a–R10b)

The separate offline producer uses `rock-mineral-v2`, a frozen October
2026 catalog and `forest-evidence-v2`. The R10 paired Builder still uses
the earlier catalog, policy and review holds. No runtime setting selects
the new policy. Retain the original survey rows, donor identities,
unidentified shares, area weights including unmapped area and all
competing components. Require the complete pinned catalog and a native
coverage constructor. Never treat a failed survey query as unmapped land.

Surface bedrock uses the D0 endpoint. Rubble contributes a provisional
half share of effective armor. Keep both source fractions distinct from
the effective YAML v2 field. The largest contributing mineral area wins
with numeric MUKEY ties. Unmapped area uses the national center.
Fully exposed OFEs keep management with a null mineral and no soil
specialization. Preserve links from Parquet to evidence, base and effective
YAML. This is a build qualification only, pending project verification.
