# Preserve gridMET humidity and offer optional Jimf dew point clipping

**Closed 2026-12-24 UTC.** Local verification complete.
[PR #889](https://github.com/rogerlew/wepppy/pull/889) includes the
[documentation PR](https://github.com/rogerlew/wepppy/pull/887) by ancestry.
Integration and deployment are separate.

[Tracker](tracker.md) · [Execution plan](prompts/completed/implementation.md) ·
[Contract checkpoint](artifacts/20261224_contract_decision.md) ·
[ADR-0192](../../adrs/ADR-0192-gridmet-dewpoint.md)

## Outcome

Both acquisition paths and mapped v2 preserve dry-day TD and the RH pair.
Jimf retains the original text default and supports a saved opt-out. The
dry-day project test read 3.7 °C checked and 0.7 °C cleared with the same
PRN bytes. See [verification and producer handoff](artifacts/verification.md)
and [independent review](artifacts/20261224_correctness_review.md).
The broader check passed 15,117 tests. The separate A4b-STOCH work can
use [this producer](https://github.com/rogerlew/wepppy/commit/245d6684b6863b32bc85a11fc2d094becd982096)
with newly acquired inputs. No cligen-rs change was made.

## Goal

Preserve below-Tmin dew points in WEPPpy point and spatial gridMET Parquet
and through mapped cligen-rs v2. Give Jimf users a checked-by-default
**Clip dew point to Tmin** checkbox in **Climate → Advanced options**.
The [control contract](../../schemas/cligen-executable-selection-contract.md#jimf-advanced-option)
specifies the seasonal ET hint and the exact direction of clipping.

The operator owns the decision. The WEPPpy implementer owns UI, state,
generation, verification and documentation. The separate
[A4b-STOCH package](https://github.com/rogerlew/cligen-rs/blob/329953b/docs/work-packages/20261224-a4b-stochastic-calibration/package.md)
owns calibration. The verification record supplies the producer revision and derivation. No calibration or cligen-rs code belongs here.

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

## Completed acceptance checks

- Record independent contract review and commit the checkpoint before code.
- Demonstrate the checked default, explicit false, persistence, read-only
  behavior and route isolation with rendered controls and project rebuilds.
- Read acquisition, mapped input, v2, generated text and final WEPP inputs.
  Prove dry-day preservation, legacy compatibility and unchanged RH.
- Run focused checks followed by the broader WEPPpy suite in the
  [execution plan](prompts/completed/implementation.md#validation-and-acceptance).
  Retain the final receipt, counts, skipped coverage and failure dispositions.
  An interrupted or preflight-only run cannot close this gate.
- Record correctness review, update user documentation and link the verified
  producer revision from the handoff. Keep deployment separate.
