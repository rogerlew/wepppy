# Preserve gridMET humidity and offer optional Jimf dew point clipping

**Scaffolded on 2026-12-24 UTC. Documentation only. Implementation pending.**

[Tracker](tracker.md) · [Execution plan](prompts/active/implementation.md) ·
[Contract checkpoint](artifacts/20261224_contract_decision.md) ·
[ADR-0192](../../adrs/ADR-0192-gridmet-dewpoint.md)

## Goal

Preserve below-Tmin dew points in WEPPpy point and spatial gridMET Parquet
and through mapped cligen-rs v2. Give Jimf users a checked-by-default
**Clip dew point to Tmin** checkbox in **Climate → Advanced options**.
The [control contract](../../schemas/cligen-executable-selection-contract.md#jimf-advanced-option)
specifies the seasonal ET hint and the exact direction of clipping.

The operator owns the decision. The WEPPpy implementer owns UI, state,
generation, verification and documentation. The separate
[A4b-STOCH package](https://github.com/rogerlew/cligen-rs/blob/329953b/docs/work-packages/20261224-a4b-stochastic-calibration/package.md)
owns calibration. Send it the verified producer revision and derivation
after the change is qualified. No calibration or cligen-rs code belongs here.

## Scope and compatibility

Require ADR-0192 and the contract checkpoint before implementation. Keep
the existing MetPy calculation, RH pair, interpolation, names, units,
PRN format and existing artifacts. Move the Jimf floor to text replacement.
An explicit false must survive a reload. An older project with no setting
keeps the historical default. Older acquisitions may have already lost dry
values. Regenerate from source when unfloored data are required. Never
rewrite prior files on load or infer clipping from equality.

The complexity budget is one Climate preference, one checkbox using the
existing advanced-option pattern and one text adjustment. Use existing
persistence, authorization and worker infrastructure. No new services,
dependencies, project migrations, generator releases or changes to other
sources. Security impact is low. Existing authorized run edits and read-only
protections apply. No dedicated security artifact is required by this scope.

## Exit criteria for implementation

- Record independent contract review and commit the checkpoint before code.
- Demonstrate the checked default, explicit false, persistence, read-only
  behavior and route isolation with rendered controls and project rebuilds.
- Read acquisition, mapped input, v2, generated text and final WEPP inputs.
  Prove dry-day preservation, legacy compatibility and unchanged RH.
- Run focused checks followed by the broader WEPPpy suite in the
  [execution plan](prompts/active/implementation.md#validation-and-acceptance).
  Retain the final receipt, counts, skipped coverage and failure dispositions.
  An interrupted or preflight-only run cannot close this gate.
- Record correctness review, update user documentation and link the verified
  producer revision from the handoff. Keep deployment separate.
