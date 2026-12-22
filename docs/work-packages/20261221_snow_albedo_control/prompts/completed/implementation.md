# Expose constant snow albedo without changing existing runs

## Purpose and context
Use WEPP-Forest-RS v1 TOML and the existing WEPP Snow options form, request and Wepp NoDb. Keep the 0.50 melt baseline and old executables. The project does not authorize release publication, vendoring, deployment or changing snow physics beyond the fixed coefficient.

## Progress
- [x] Identify the legacy coefficient, control path and release constraints.
- [x] Ratify the contract, record two independent reviews and commit the checkpoint.
- [x] Change Rust and test shared hillslope and channel behavior. Test WEPPpy from form to emitted controls.
- [x] Update calibration guidance and retain local evidence.

## Decision Log
The operator requested the TOML field, existing default, Snow advanced field, NoDb serialization, calibration guidance and a WEPPpy ADR. On December 21 PST the operator authorized two reviewers and local commits.

## Surprises & Discoveries
The installed 261222 release denies unknown fields. Avoid writing the new key for the default. No trust changes.

## Execution and recovery
Use isolated branches from WEPPpy be2556d34 and Rust cad39231. Use the contract decision as the compatibility, security and regression plan. Run Cargo tests and a snow fixture through the new local executable. Run targeted WEPPpy tests and inspect generated controls. Reverting both changes and resetting any custom settings to 0.50 restores previous behavior.

## Outcomes & Retrospective
Verified locally in the Rust release build and in WEPPpy tests. The installed release lacks the custom setting.
The operator chose unrestricted watershed-only reuse. Preserve existing passes and apply current settings to the prepared role without new provenance fields.
