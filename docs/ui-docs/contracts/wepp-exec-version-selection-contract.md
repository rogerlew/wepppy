# WEPP Exec version selection

**Forest 261222 inventory.** The [Forest native contract](../../schemas/forest-native-contract.md#installation-and-choices) takes precedence for its scope. For Rust, the approved public release and paired runtime checks replace Fortran build and library requirements. On Forest, choose `wepp_forest_rs_261222` in WEPP Exec or Config Builder. Both Palouse Agriculture presets use this pair. Saved 261221, 261220, 261219 and WQ beta choices remain visible for correction.


Show the installed Forest choice with source and citation links separately from the recorded model in completed run summaries and reports. A saved retired choice needs explicit correction. See [run provenance](../../schemas/forest-native-contract.md#source-and-citation).

On ordinary projects and manual WEPP-WQ projects, put WEPP Exec first in Advanced Options. Keep one binary field and the same saved selection. Identify the installed Rust choice by its exact ID. In the manual editor reflect the current form selection, including after a module toggle, and direct users to a compatible choice from the live list. Opening the editor or changing the field must never launch a run.

This contract applies to **WEPP Advanced Options > WEPP Exec** on the run page.

- Offer the explicit versions allowed for the project. Exclude the deprecated
  `latest` alias from the choices a user can pick.
- If the saved version is `latest`, display it as the current value and keep
  the saved setting until the user picks an explicit version. Show the
  deprecation hint only while `latest` is selected.
- Preserve [executable capability and validation rules](../../schemas/wepp-executable-selection-contract.md#run-page-deprecation-of-latest-2026-11-20)
  and the existing pin to `wepp_dcc52a6`.

This retains compatibility for saved projects while making the executable
version explicit for future selections. Changing what an alias means would
make reruns harder to reproduce and trace.

## Hillslope pollutants

[POL-01](../../schemas/wepp-pollutants-contract.md), approved 2026-12-19 UTC. Implemented and locally validated. Observe existing selection and hourly controls. Switch between legacy phosphorus and opt-in pollutant fields using verified capabilities.

## Hillslope sediment tracing

TRACE-01, approved 2026-12-22 UTC. Implemented and verified locally. Show a collapsible Hillslope Sediment Tracing card in WEPP Advanced Options only for the currently selected, project-allowed Forest executable advertising tracing v1 and event thresholds under the [native contract](../../schemas/forest-native-contract.md#routed-sediment-files). Reevaluate on selection changes without a request. Missing, invalid or retired metadata leaves the card unavailable and unrelated controls usable. Avoid new binary probes during rendering.

Offer a checkbox and a minimum daily hillslope export in kg. Show the saved settings, with off and zero for older runs. Explain annual delivery at the outlet, possible increases in routing time and memory, and why a positive cutoff gives lower bounds. Keep the cutoff editable when tracing is on. Submit explicit false when unchecked. Omit the disabled cutoff, both hidden fields and both fields on no-prep and SWAT actions. Switching back restores the current form preferences. Preserve read-only protections. Malformed saved state must leave the form usable with a visible correction path. Changing a field alone never starts a run.
