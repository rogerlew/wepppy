# Recorder correctness review

Codex, 2026-12-23 UTC, perf/wepp1-recorder-opt-in after contract 7486e214b. Scope covers [recording policy](../../../../wepppy/profile_recorder/PROFILE_TEST_ENGINE_SPEC.md#recording-policy) and [controller behavior](../../../ui-docs/controller-contract.md#optional-profile-recording).

## Outcomes and compatibility

The existing browser switch still wrapped WCHttp when initially disabled. The new regression failed on that wrapper before the change. The shared page, report container, three regional pages and batch layout now set the policy before the bundle. Missing, empty, false and string flags leave ordinary pages usable. Only a true run opt-in permits capture on wepp1. Missing Ron on submission produced 204 without recording. The real writer retained an existing file unchanged when disabled and created an audit event and draft in the opted-in run even with a conflicting payload destination. Malformed submissions and invalid CSRF tokens still failed. Run authorization and promotion are unchanged.

## Evidence and limits

The merged production Compose configuration read back the web flag as false and retained inherited environment keys. Chromium exercised the rebuilt controller bundle in the rendered base shell with a mocked Landuse response. The report request succeeded in all modes. Ordinary capture sent zero recorder POSTs. The explicit profile and deployment default each sent one. This exercise covers the browser transport. Verification of the production service and shared storage remains a separate rollout check. No live speedup or 502 repair is inferred.
