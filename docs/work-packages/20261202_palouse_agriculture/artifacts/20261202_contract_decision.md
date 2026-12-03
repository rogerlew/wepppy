# Palouse Agriculture contract checkpoint

Starting revision `5bb596bda`. The operator requested execution on December 2, 2026. The [MVP](../../../schemas/palouse-agriculture-mvp.md) defines the entitlement, preset, catalog, conditional WQ inputs and scenario behavior. Reviewed interfaces include selected landuse edits, uploaded landcover, Omni baseline and management-driven WEPP-WQ. Implementation is pending. The class-82 treatment and catalog scientific assumptions require resolution before publication.

## Compatibility and recovery

Persist the original class per hillslope with source raster, mapping and delineation identity, separately from current management. On reload of an older project, recover provenance only when the source, effective mapping and geometry can be verified. Otherwise require a successful landuse rebuild for Agriculture. A verified empty footprint is valid. Reject partial replacement uploads, unmapped codes, unsupported binaries and missing required chemistry before publishing or starting the dependent run. A missing management input-source setting retains manual WQ semantics. The Palouse catalog uses exact matching to avoid the legacy corn/soybean mapping. NoDb writes use the existing lock and child-local scope. Security review covers launch, direct mutations, uploads and worker-owned files. Verify the complete positive and negative cases against the MVP acceptance section.

## Independent review dispositions

The two independent reviewers approved the interface mechanics. Match effective catalog identity during legacy recovery. A valid empty footprint yields an explicit no-target outcome before child creation. Missing or stale provenance instead requires Build Landuse. Verify beta 2 format compatibility in addition to the capability boolean. Record product analysis, placement, crop proxies, chemistry initialization and calendar assumptions in the parameterization ADR before publishing any affected option. Catalog selection and scientific approval are pending.
