# ESDAC run loading correctness and user experience review

The independent correctness reviewer approved the pending implementation against ce699cf81 at 2026-12-16 00:32 UTC. The root agent ran the checks. See the [decision and failure class](20261215_contract_decision.md) and [security review](20261215_security_review.md). The contract commit precedes implementation 514eef518. No unresolved high or medium findings.

## Goal and failure behavior

Open the project, see existing results and correct invalid soil inputs without support intervention. The [ESDAC project defaults contract](../../../schemas/esdac-soil-source-contract.md#project-defaults-for-a-missing-subsoil-material) now confines an invalid profile to the editor. The prior 500 message explained the failure after the user had already lost access. An unrelated render exception still produces the existing error page. Authorization and project authority errors keep their original handling.

## Stored states and actions

The actual Soils serializer, reader, validator, run page body, soil include and shared macros are exercised in tests/weppcloud/routes/test_esdac_run_loading.py. Eight cases initially failed with InvalidSubsoilProfile. Distributed coordination uses the existing test double. Unrelated includes and outer chrome are omitted.

| Stored state | Result |
| --- | --- |
| Absent, null, empty mapping | Preset values render |
| Valid custom profile | Exact values survive a cold read |
| Two legacy aliases | Disk and cached reads recover custom values without a write. A later save uses canonical names |
| Legacy object attributes | Historical attributes migrate. Nested keys, string values and the profile survive |
| Partial, mixed keys, hostile, invalid density, wrong type | Run body renders, guidance and blank fields appear, saved bytes are unchanged, strict reader rejects |

The read-only branch shows owner guidance and disabled fields. Inactive fields are hidden and disabled. An ineligible builder omits the editor. The existing Soil controller test switches modes and checks submission. In tests/microservices/test_rq_engine_soils_routes.py the HTTP admission test rejects omitted, partial and blank inputs against malformed saved state before changes to settings or completion markers. A complete form replaces the profile and the recorded job input and reloaded values match. Queue execution is doubled.

## Visible output and disposition

The local warning uses the existing alert pattern and the shared collapsible card and number fields. The reviewer noted that warning text could suggest a correction had failed. The final text describes the values when the page opened. Chromium readback on the rendered invalid-profile page confirmed the visible warning, six empty editable controls and Build Soils button. At 390 px the fieldset originally extended 26 px beyond the viewport. Applying the existing mobile field layout to ESDAC gave a 290 px fieldset within 390 px. At 1152 px the editor remained 772 px wide.

The changed consumer is the rendered page. The [tracker](../tracker.md) records production template readback, unchanged artifact hashes, test gates and limitations. The repair required no new scientific inputs or model execution. The candidate has no deployment claim.

At 2026-12-16 00:36 UTC the independent reviewer confirmed the warning disposition, helper placement, regression additions and mobile layout on 514eef518. Approved with no outstanding findings.
