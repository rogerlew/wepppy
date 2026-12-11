# Omni Agriculture treatment ordering

The operator requested alphabetical ordering of the current descriptions in the Omni Agriculture select on 2026-12-11, superseding the proposed rotation/tillage/fertilizer grouping. Starting revision 0a464ec35. The intended presentation change is in the scenario selection section of docs/schemas/palouse-agriculture-mvp.md. The shared controller contract continues to govern selection and serialization.

Sort whole displayed descriptions without extracting fields. Preserve each key, the existing new-row selection and saved values. Missing or empty catalogs retain their existing handling. Duplicate or custom descriptions retain independent keys. There is no change to authorization, transport, storage or execution. Verify displayed order with non-ID-ordered labels, default selection and saved-key round trip in the controller DOM test. Implementation conformance pending.

Independent catalog and UX reviews both accepted the change and identified the implicit first-key default. Capture that key before sorting and verify it in the regression test.
