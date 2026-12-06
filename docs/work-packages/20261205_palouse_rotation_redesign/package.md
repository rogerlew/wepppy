# Palouse Agriculture rotation redesign

Implemented and qualified with WEPP-WQ beta 5 revision 3. The comparisons verify the modeled field operations, nutrient budgets and tillage responses on the selected fixtures. Regional field calibration remains open. [Release results and limits](artifacts/corrected-qualification/beta5-revision3/results.md)

Give a Palouse project owner a defensible choice of cropping history, tillage and nutrient program. The current catalog assigns one treatment to generic cultivated land. The replacement separates identifying cropland from deciding how to manage it. [Mapping contract](../../schemas/palouse-agriculture-rotations.md) · [Decision record](../../adrs/ADR-0169-palouse-rotation-selection.md)

**Scope.** Source and qualify the four rotation schedules across three fallow-frequency groups, expose supported combinations in Build Landuse, Landuse, Modify Landuse and Omni Agriculture, and verify WEPP/WEPP-WQ outputs and reports on fresh projects. Keep existing treatment-coded uploads, original-crop footprint semantics and noncrop behavior in the redesigned workflow. The owner waived compatibility with earlier beta catalog values. The owner expanded the package to correct the shared WEPP-WQ mineral phosphorus transfer after native qualification detected cumulative numerical drift. Existing beta project migration, automatic crop-history inference and a phosphorus-placement experiment remain outside this package.

**People and evidence.** The interface owner owns release decisions. Erin Brooks and Mariana Dobre are domain contacts for local histories and management assumptions. The implementation owner should inspect their existing Hangman materials as candidate sources and identify any crop proxies. Release evidence must distinguish measured field records, trial treatments and modeled alternatives.

**Complexity budget.** Add a PalouseAg NoDb controller inside the existing locked landuse build. Read the bundled LFS raster, extend the catalog and use the current landuse selectors and Palouse Agriculture access group. Use the existing WEPP and WEPP-WQ runners. No additional service, runtime geospatial data feed or database is planned.

**Security impact: low.** The new choice uses the existing authorized run-edit path and server-side catalog allowlist. Include direct-request validation in correctness review. Reassess security impact if implementation introduces a new access boundary.

**Exit.** Trace watershed pixel counts, the resulting default and owner overrides through durable assignments, physical operations, chemistry, native outputs and both baseline and Omni reports. Record any unqualified combinations explicitly. Qualify both occasional-fallow frequencies with paired fertilizer programs. [Tracker](tracker.md) · [Active ExecPlan](prompts/active/implementation.md) · [Correctness review](artifacts/correctness-review.md)
