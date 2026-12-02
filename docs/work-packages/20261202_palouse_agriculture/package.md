# Implement the Palouse Agriculture Internal Beta

**Status** — Implementation in progress. The contract checkpoint passed. Catalog publication awaits the complete tillage and fertilizer treatment for the approved wheat–barley–fallow rotation and validation of its chemistry inputs. Starting revision is `add6ddd54` on `docs/palouse-agriculture-mvp`.

A beta tester should be able to delineate a Palouse watershed with WBT, choose a rotation, tillage and fertilizer treatment in the existing landuse selectors, and compare erosion and hillslope chemistry between a parent and two Omni Agriculture children. The draft specification owns the detailed behavior and acceptance cases. [MVP specification](../../schemas/palouse-agriculture-mvp.md) · [ExecPlan](prompts/active/implementation.md) · [Tracker](tracker.md)

## Scope and ownership

The interface owner selects the initial cultivated-cropland treatment. The catalog implementer records the sources for rotations and fertilizer programs. Mariana Dobre and Erin Brooks authored the Hangman Creek source managements. The implementation spans the project registry, Landuse, WEPP-WQ and Omni. Keep the beta to single-OFE continuous hillslope runs, two practical N programs per supported treatment, existing landuse controls and the run browser. Watershed outlet nutrient prediction, regional calibration and an agricultural editor are outside the MVP.

**Existing inputs.** Reuse the EPA Palouse Hills boundary, the beta 2 release pair and the canonical soil build. The manual WEPP-WQ beta already stages saved manifests. The new work is to generate complete inputs from the selected management and exercise them in the ordinary parent and scenario workflows. [Boundary](../../../wepppy/weppcloud/static/mods/palouse/palouse-hills.geojson) · [WEPP-WQ contract](../../schemas/wepp-wq-contract.md) · [Soil decision](../../adrs/ADR-0160-agricultural-hillslope-ksflag.md) · [Prior specification review](../20261202_palouse_spec_review/tracker.md)

**Complexity budget.** Use existing WBT, NoDb, Omni, RQ and WEPP-WQ facilities. The planned additions are one preset and catalog, additive source-class provenance in Landuse, management-owned WQ preparation, and one Omni scenario type with a treatment selector. The package adds no service, database, queue or executable.

## Exit criteria

Trace a tester’s selected key and original landcover class through reload, the generated management and soil, the manifest and its chemistry files, the native hillslope invocation, and fresh daily results. Demonstrate a corrected raster, a mixed parent, a Reduced N child and a Reference N child. Read the dated doses, comparable erosion outputs and daily chemistry for matching hillslope IDs. Show that an existing manual WQ project still works. Retain evidence against every acceptance case in the specification. [MVP acceptance](../../schemas/palouse-agriculture-mvp.md#mvp-acceptance)

**Security impact is high** for the planned implementation because launch entitlement, uploaded raster mappings, run-scoped generated files and scenario execution cross existing request and worker boundaries. The scaffold schedules independent reviews before implementation closeout. [Security review](artifacts/20261202_security_review.md) · [Correctness review](artifacts/20261202_correctness_review.md)
