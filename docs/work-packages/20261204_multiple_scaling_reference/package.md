# Multiple Scaling Reference Location

Opened 2026-12-04 UTC. Status: scaffolded for contract review.

## Purpose and scope

An uploaded climate may represent a valley weather station miles from the watershed. Treating that station as the watershed centroid loses the station-to-watershed part of the PRISM gradient. Let a modeler choose the reference for an uploaded user-defined climate in Multiple spatial mode. Both reference choices need quality assessment, including the established centroid path.

The requested labels, default, ownership and help destination are recorded in the [decision draft](artifacts/20261204_contract_decision.md). This package assumes the new choice applies to user-defined uploads that already support Multiple. A generated climate header can identify the CLIGEN parameter station even when the forcing represents another location. Extending the choice to generated datasets requires a separate applicability decision.

## Deliverables and acceptance

- A reviewed canonical contract and standalone checkpoint preceding implementation.
- An Advanced Options control whose selection reaches the upload, survives reload and is recorded with the resulting revision. Adjacent help opens the specific User Summary section.
- WEPPpy obtains comparable PRISM monthly normals at the selected reference and existing hillslope points. The same numeric inputs produce the same revision in either mode.
- Reproducible synthetic comparisons, including daily and breakpoint files, plus end-to-end readback of the climate actually consumed by WEPP. Record valid extremes, actionable quality warnings and explicit failures.
- A correctness review of the rendered control, request, persisted selection, resolved coordinates, generated daily records, WEPP inputs, fresh execution and climate report.

## Complexity and security

Reuse the existing upload, climate controller, PRISM dataset access, task and revision writers. Budget one additive selection and scoped diagnostics. A demonstrated writer defect may warrant a mode-independent wepppyo3 fix. Record reproduction and recovery cost before extending the budget. Security impact is low: existing authorized upload with a bounded enum and coordinates parsed from its file. Keep data sources server-owned and preserve run access, upload validation and locking. Dedicated security review is not required at scaffold stage.

[Execution plan](prompts/active/implementation.md) · [Tracker](tracker.md) · [Initial synthetic results](artifacts/synthetic-results.md)
