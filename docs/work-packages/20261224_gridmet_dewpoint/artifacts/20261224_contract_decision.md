# Contract decision for gridMET dew point

**Prepared 2026-12-24 UTC. Reviewed and approved for implementation.**

The WEPPpy starting revision is `5cadfcc7e043dbe95c93381aa0b4c00e4d65f077`.
This is a change in intended behavior. The operator requested unclipped
gridMET inputs, the Jimf control, its checked default and seasonal ET hint.
[ADR-0192](../../../adrs/ADR-0192-gridmet-dewpoint.md) is required.
ET guidance is operator supplied. The acceptance test verifies weather
processing and does not establish a site-specific ET improvement.

## Authority and delta

[CLIGEN-01, gridMET dew point](../../../schemas/cligen-executable-selection-contract.md#gridmet-dew-point)
defines the amended behavior. Keep the existing immutable generator
selection, [project configuration](../../../schemas/project-owned-config-contract.md),
[controller contract](../../../ui-docs/controller-contract.md),
[NoDb persistence](../../../schemas/nodb-persistence-concurrency-contract.md),
[climate operation selection](../../../schemas/rq-controller-state-contract.md#climate-operation-selection-on-reload),
[report lineage](../../../schemas/climate-parquet-lineage-contract.md)
and [precipitation scaling](../../../schemas/climate-precipitation-scaling-contract.md).
The stored preference is a run edit. It cannot override generator selection.

Today both gridMET clients floor TD before writing Parquet. This loses
dry-day differences. Preserve the existing MetPy estimate in source and
mapped artifacts. Move the lower bound to the legacy text consumer.
Make it optional only for Jimf gridMET. Preserve existing text edits on
other PRN routes, including Rust PRN, for compatibility with ADR-0190.

## Proposed field round trip

Use the existing advanced-option checkbox and run-scoped POST pattern.
The following bindings are for review before coding.

| Boundary | Proposed binding |
| --- | --- |
| Render | `checkbox_clip_dewpoint_to_tmin` with action `clip-dewpoint-to-tmin` and the linked contract's label and hint |
| Save | `WCHttp` and `url_for_run("tasks/set_clip_dewpoint_to_tmin/")`, JSON Boolean `state`, existing form CSRF and authorization |
| Store and reload | `Climate.clip_dewpoint_to_tmin` backed by `_clip_dewpoint_to_tmin`, explicit false preserved, absent defaults true |
| Build | Snapshot the effective value once. Both project and hillslope workers consume it for eligible text replacement. |

## Stored states and expected outcomes

| State | Required behavior |
| --- | --- |
| New or legacy, field absent | Checked on eligible Jimf projects. Reading does not mutate the project. |
| Saved true or false | Show the persisted choice and apply it to the next eligible rebuild. |
| Present but empty, null or malformed | Keep the page available. Report invalid state for dependent actions and allow correction through an authorized save. |
| Older acquired Parquet | Remains readable. Reacquire to recover the derived dry-day signal. |
| Published, working or failed build | Retain accepted files and normal visibility of attempts, failures and archives. Do not mutate prior output on toggle. |

## Request and execution combinations

Exercise checked, unchecked and omitted settings with explicit and implicit
Jimf selection, single and multiple gridMET, both Rust policies and an
unrelated mode. Check transitions in and out of mode 11. An omitted field
on an ordinary build must retain the saved value. An empty, missing or
non-Boolean save must fail without mutation. Check authorization, read-only
mode, CSRF failure and stale edits during a build. Reject prohibited writes
and surface failed saves. Unrelated controls remain usable. The security
impact is low because the new edit uses the existing authorized run boundary.

## Review and disposition

The operator explicitly authorized execution of this package, ADR-0192
and the matrix above on 2026-12-24, superseding the documentation-only
stage. Preserve the [CSRF](../../../schemas/weppcloud-csrf-contract.md)
and [RQ response](../../../schemas/rq-response-contract.md) boundaries.
There is no change to queue topology, privileges, release or calibration.
The only additional state is the optional Boolean. No migration, column,
type or unit changes are required. Compare source-derived TD and exact RH
through both writers, mapped input and v2, then check published text,
report, prepared WEPP files, model execution and restoration.

Two independent read-only reviews of PR #887 at
`7f34ec0cc0328b0853c35ecec3debb744000da64` approved the change with
no blocking findings. All recommendations are accepted.

- 15:14:18 UTC, contract_ui (QA). Added the authority references above.
  Require strict JSON Booleans on the dedicated save. Test immediate build
  during a pending save, failures, forged build fields and correction of
  invalid saved state. Ordinary builds do not persist this option.
- 15:14:22 UTC, contract_science (correctness). Exercise Rust PRN,
  SNOTEL and DEP NEXRAD against gridMET Tmin, stale multiple builds and
  unrelated modes. Preserve spatial PRN suffixes and existing rejection
  of incomplete mapped forcing. Isolate Celsius inputs from PRN rounding.
