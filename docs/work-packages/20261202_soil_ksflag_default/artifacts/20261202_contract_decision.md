# Generated soil ksflag decision

Starting revision `c0d6a5753`. On December 2, 2026 the operator explicitly selected a default of 1 for new non-Disturbed builds, including noncropland, preserving saved and explicit settings. This is a parameterization change. ADR-0160 and the Palouse MVP agricultural soils section record the rationale and scope. The existing uploaded-input and Disturbed lookup contracts continue to govern their own soil files. The existing Soils control reads and writes the project value. Its explanatory text needs to reflect the new default. Implementation conformance is pending.

An absent setting on creation follows module membership. Both explicit booleans override it, including in flattened configs. Existing projects reload their saved value. The existing config and request parsers retain their empty/null and malformed-input semantics. No new inputs, permissions, locks, or filesystem boundaries are introduced. Verify generated and prepared headers across the legacy SSURGO and Disturbed builds.

## Review disposition

Two independent read-only reviews checked implementation compatibility and artifact acceptance. Both flagged the shared-file statement as specific to non-Disturbed builds. The amended ADR confines the writer policy to existing consumers, preserves regional parameterizations, explicitly covers retained flattened false, and distinguishes the single-OFE Disturbed lookup from its combined multi-OFE header. Both reviewers accepted the decision with those clarifications.
