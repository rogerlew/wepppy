# WEPP executable capabilities and selection (CBEXEC-01)

**Forest 261222 inventory.** The [Forest native contract](forest-native-contract.md#installation-and-choices) takes precedence for its scope. For Rust, the approved public release and paired runtime checks replace Fortran build and library requirements. On Forest, choose `wepp_forest_rs_261222` in WEPP Exec or Config Builder. Both Palouse Agriculture presets use this pair. Saved 261221, 261220, 261219 and WQ beta choices remain visible for correction.


Status: original CBEXEC-01 implemented and reviewed; MOFE-EXEC-02 amendment
authorized 2026-11-06; selection repair scoped-tested and hotfixed on wepp1.

## Purpose and authority

Users must be able to select newly installed WEPP releases for existing Config
Builder projects without recreating the project or refreshing its config.
Executable availability is deployment state, not a creation-time project
restriction. This contract amends the binary member only of project-owned
capability authority; all non-binary axes, geometry, authorization, read-only,
CSRF and NoDb locking rules remain authoritative. No default or saved executable
is automatically changed. `wepp_260803` remains the Builder default.

## Release declarations

The existing `wepp-binary-release-metadata-v1` sidecar `features` object gains
strict boolean `mofe_supported` and `single_user_defined_inputs_supported`
members. The second declares support for the native formats and limits in the
Single User-Defined input contract, not arbitrary uploaded files. Each feature
must be true in both runner-resolved watershed and hillslope sidecars to admit
a new selection requiring it. Missing sidecars or missing members mean unknown
support, never date/name inference. False means unsupported. Non-boolean
members, mismatched paired declarations, malformed metadata or a declaration
whose SHA-256 does not match its executable fail explicitly. Sidecars bind
the resolved binary name and agree on release tag and source repository, branch
and commit; positive declarations require that provenance. Single-OFE
ordinary selection does not require either optional feature.

The sidecar generator on wepp-forest's default branch owns declarations. Its
refresh mode must verify existing name, role, release, source identity and
binary hash before changing capability fields. Preserve build time, all
existing provenance, PASS-format declarations and validation records. Remint
both roles of 260803 and261010, then vendor identical sidecars. Executable
bytes are unchanged. Declare upload-reader support only after equivalent
native input validation. Future releases declare their capabilities during
minting; no WEPPpy release-name allowlist is permitted.

## Builder and existing projects

Use the complete unique `get_linux_wepp_bin_opts()` provider output for
ordinary single-OFE choices. Multiple OFE executable selection requires declared
MOFE support independently of the delineation backend: TOPAZ and WBT projects
with the same input requirements receive the same installed compatible releases.
Checked single-file upload projects additionally require declared input-reader
support. Keep their existing feature exclusions, native source validation,
maximum OFE count and buffer prohibition. Unsupported selections produce
field-specific errors; do not silently replace the requested executable.

The Builder registry revision must include effective sidecar capabilities as
well as existing role-byte identities. Each process loads the shipped registry as specified in section 7.2 of the
[project-owned config contract](project-owned-config-contract.md#72-builder-creation).
A newly deployed capability change therefore triggers the existing stale-schema
conflict for a description obtained under the previous revision. New stored
graphs record actual compatible tuples; historical graphs with only the
260803 MOFE tuple remain readable without consulting live sidecars. Stored
graph validation still rejects invalid axes, references, defaults, duplicate
tuples and unsupported backend/representation pairs. It must not require one
release name as the only MOFE tuple.

If no installed binary declares MOFE support, ordinary single-OFE creation and
selection remain available. The graph retains its supported geometry axes but
has zero MOFE executable tuples, so the UI cannot offer MOFE for that provider
state. Only this optional representation may lack an executable tuple; binary
and backend participation and all other closure checks remain required.
Structural identity describes geometry independently of currently installed
binary support: TOPAZ/single, WBT/single and WBT/multiple where the corresponding
axes exist. This preserves historical accepted structural identities and avoids
turning missing optional metadata into a global Builder outage.

Existing flattened schema-v1/v2/v3 projects use current installed compatible
binary choices in the run page and paired submission/schema surfaces. Preserve
their stored backend/representation authorization. Do not regenerate project
config, update its manifest or migrate other capabilities merely to select an
executable. The selected executable persists through the existing Wepp lock and
reload contract and is used by preparation and execution. Schema enums and
operation metadata must describe the same effective binary choices as the UI
and submission validator; their freshness identity must reflect live binary
capabilities. Model-authority metadata retains the complete stored-authorized
geometry with live compatible tuples, while the executable field enum is
filtered for the current input requirements. `executable_revision` identifies live role
bytes and declarations separately from the stored `provider_revision`.

### Run-page deprecation of `latest` (2026-11-20)

WEPP Exec excludes the deprecated `latest` alias from new selections on the
run page. This is a presentation exception to parity with the schema enum.
The provider, API and submission validator retain existing acceptance rules.
The [WEPP Exec version selection contract](../ui-docs/contracts/wepp-exec-version-selection-contract.md)
defines how the run page displays a saved alias.

### Backend-independent executable compatibility (2026-11-06)

Selection conformance: 305 scoped tests and wepp1 template/schema checks pass.
Full model-output conformance was not rerun for this hotfix. Operator-authorized
correction following the `bronzed-liberator` incident.

Executable compatibility is determined by installed release capabilities,
whether MOFE is enabled, and required native upload-reader support. It must not
be filtered by delineation backend, including when a legacy preset is stored as
a flattened configuration without a Builder capability graph. Apply this rule
to MOFE projects with or without flattened configuration. For equal input
requirements, TOPAZ and WBT must expose identical eligible binary enums in the
run page, submission validator, and schema surfaces.

Geometry authorization remains a separate concern. This amendment does not
add TOPAZ/MOFE to Builder creation or rewrite stored graph geometry. Schema
model-authority tuples must retain only stored-authorized backend/representation
pairs, then combine those pairs with compatible live releases; do not derive
geometry authorization from the executable selector. Invalid stored capability
metadata still fails explicitly. Ordinary non-flattened single-OFE behavior,
saved legacy selection, omission, and exact installed-ID validation retain their
existing contracts.

Rationale: the WEPP executable consumes prepared model inputs, and its MOFE
support does not depend on which tool delineated the watershed. The previous
WBT gate erased all eligible releases for working TOPAZ/MOFE presets and left
only the saved release visible. Changing the project's backend or recreating it
is not an acceptable repair.

An omitted field preserves saved selection. A previously saved binary no longer
available or lacking a newly required declaration remains visible as current
legacy state; unchanged legacy submissions retain established behavior. It
must not be advertised as an eligible new choice, and another executable must
never be substituted silently. Explicit changes must be exact installed
provider IDs and satisfy required features before any NoDb mutation or enqueue.
Use existing current-value and disabled-option metadata to distinguish saved
legacy display from eligible choice enums; do not put a disabled current value
back into the eligible enum merely to render it.
Reject arbitrary paths and unknown IDs. Ordinary legacy non-flattened
single-OFE projects retain their existing selection behavior unless the user
changes to a new executable on a capability-governed upload path. Non-flattened
MOFE projects follow the backend-independent MOFE capability rule above.

## Evidence and limits

Cover absent/empty declarations, true/false, malformed values, mismatched roles,
stale hashes, sidecar changes during description/create, old graphs, saved legacy
choices and hostile IDs. Exercise real save/reload and prepared-run executable
selection; retain current binary identity and actual generated MOFE outputs.
Preserve source soil/management inputs. Capability support does not establish
numerical stability for every project. Changing releases requires matching
hillslope and watershed outputs under the existing runner/PASS contracts.

## Soil input capacity (2026-11-18)

Paired sidecars may declare integer `features.soil_input_capacity` in [1, 23].
This is separate from boolean selection features; boolean capability APIs retain
their current return shape. Missing declarations retain historical ten-horizon
behavior. Both roles must agree, and explicit capacity declarations require the
existing release/source and executable SHA-256 checks. Invalid types, bounds,
role/source/digest or paired mismatches fail explicitly. Capability freshness
includes the effective capacity. The new release declares 23 input horizons,
while calculation capacity remains ten. No automatic project/default migration.
Before invocation, validate consumed soil counts against the selected pair.
Generated writers enforce the same limit before publication. Uploaded-input
admission/byte-preservation policy remains unchanged. See ADR-0150 and the
generated-soil boundary contract for propagation and artifact acceptance.

Provider role identities retain their historical form for effective capacity ten.
Other capacities append `:soil_capacity=N` (integer 1–23); capability-graph
validation accepts both forms. This binds changed capacity to registry freshness
without invalidating historical identities solely through serialization changes.

## Hillslope pollutants

[POL-01](wepp-pollutants-contract.md), approved 2026-12-19 UTC. Implemented and locally validated. Expose the verified matched pair mode independently of WQ. Preserve legacy selection and ordinary runs without v1.

## Disturbed OSS qualification exception

For the isolated [Disturbed OSS recipe](disturbed-oss.md#fixed-recipe-exception-and-errors)
only, use the four-field alternative inside the Builder v2 envelope and the
server-resolved 2015 station database. Only the paired application admits
the candidate executables. No change to ordinary clients or deployment.
Implemented for local qualification.
