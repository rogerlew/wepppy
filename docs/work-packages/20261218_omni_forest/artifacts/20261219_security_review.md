# Omni Forest security review

## Metadata and triage

Independent security reviewer, 2026-12-19 06:17 UTC, rechecked 06:26 UTC. Reviewed the task/omni-forest-support working diff over cb08513af, including the new omni_forest.py, against the [checkpoint](20261219_contract_decision.md) and [native contract](../../../schemas/forest-native-contract.md#omni-scenarios-and-contrasts). High impact. Workers read from several related projects and replace child workspaces. Valid shared climate and watershed links, ordinary Fortran workflows, unchanged selections and empty optional settings must remain usable.

## Findings

| ID | Severity | Finding and disposition | Status |
| --- | --- | --- | --- |
| SEC-01 | High | Cleanup could act on redirected ancestors before clone admission. In omni_state_contrast_mixin.py, skipped and stale cleanup now use child_root or _contrast_workspace. The sidecar directory checks both trees and _atomic_text replaces the final link instead of writing through it. The redirected skip, stale, build and sidecar tests preserve unrelated files. | Resolved |
| SEC-02 | Medium | A completed model generation could outlive a failed scenario admission or a replaced baseline. omni_forest.binding now calls current_child for each distinct nonbaseline source at queuing, before reset and again in finish_contrast. scenario_current requires the scenario receipt to match the child, dependency and baseline identities. A retained loss file alone fails. This adds no pass decoding or full-generation scan. | Resolved |

## Verdict

**Pass for SEC-01 and SEC-02.** No unresolved security findings from this review. No risk acceptance needed. Correctness, environment qualification and release decisions remain separate.

## Surface checks and evidence

The existing route authorization and feature checks remain in place. Run and dry-run paths now check active contrasts before rebuilding sidecars. The pooled job carries selection metadata, and the worker compares it before reset and checks inputs again at publication. The runner retains the verified executable pair, argument arrays, bounded stderr, deadline and cancellation. No changes to credentials, network access, CI, dependencies or agent permissions.

A direct host Python check used temporary local directories and the actual child_root and _selected_passes functions. A valid two-source selection with a shared climate link passed. An unrelated stem, a redirected pass and a redirected clone root were rejected. Redis was unavailable to the import-time diagnostic. This check exercised local file handling only. See the [separate CLI evidence](routing-probe.md) for model results.

The recheck inspected tests/nodb/mods/test_omni_forest.py and the supplied wctl result /tmp/of121/test2 (394 passed, 2 skipped, receipt 57cfb1f4b5b44adcb374476f3e325f3d). The tests cover replacement of a source generation, a missing child receipt, redirected paths and reuse of unchanged pass identities without hashing. The supplied /tmp/of121/live3.log records a six-year, three-hill Forest worker replay. The agriculture scenario and contrast job trees finished and the unchanged contrast replay dispatched no leaves. The log includes parent/child working-directory warnings. Job status alone cannot establish file integrity.

## Artifact observability and sign-off

The review covers application-owned scenario and contrast receipts, controls, selected pass identities and output loss publication. The worker log displays comparison values. It does not establish browser downloads or archive/restore byte equality. No visibility exception requested. Independent security reviewer signed off the two fixes on 2026-12-19 at 06:26 UTC. Package owner approval remains separate.
