# Palouse Agriculture implementation tracker

**2026-12-02 22:00 UTC** — Package opened against `add6ddd54`. The specification review and soil-default work are prior inputs. Interface implementation and beta acceptance are pending. [Brief](package.md) · [Active ExecPlan](prompts/active/implementation.md)

| Milestone | State | Evidence to retain |
| --- | --- | --- |
| 1. Catalog decisions and contract checkpoint | Ready to start | Approved class-82 key, publishable treatment list, source and proxy record, migration plan and reviewed contract commit |
| 2. Preset, access and catalog loading | Queued after 1 | Authorized launch, refused direct creation, WBT extent checks, exact map resolution and complete treatment entries |
| 3. Landuse builds and edits | Queued after 2 | NLCD and corrected-upload classes before edits, current keys after edits and reload, source identity after rebuild |
| 4. Management-owned WQ and shared soils | Queued after 3 | Mixed parent run, dated N schedules, shared-map-unit soil headers, native outputs and manual-beta regression |
| 5. Omni Agriculture and beta acceptance | Queued after 4 | Parent and two child comparisons, direct and queued reruns, independent review dispositions and tester instructions |

## Decisions still needed

- Choose the initial class-82 rotation, tillage and fertilizer key. Identify the supporting management file and receiving crop for each application.
- For each proposed release option, resolve product analysis, placement, initial conditions, crop reference names and shared crop proxies. Resolve barley and fallow rates for their rainfall zones before publishing those choices. The wheat–lentil pair is the first comparison case.
- Record the evidence for adopted parameterizations under the repository ADR standard. Record deferred catalog entries and the missing source for each. [Catalog and open default](../../schemas/palouse-agriculture-mvp.md#management-catalog) · [Fertilizer programs](../../schemas/palouse-agriculture-mvp.md#fertilizer-programs)

## Evidence and handoff

Attach the reviewed contract revision, changed paths, test commands and receipts, run-relative inputs and outputs, and review dispositions as work proceeds. Record local validation, environment validation and deployment separately. The prior soil package has targeted regression evidence and records its broad-suite limitation. [Soil validation](../20261202_soil_ksflag_default/tracker.md)
