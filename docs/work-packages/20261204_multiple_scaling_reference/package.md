# Multiple Scaling Reference Location

Opened 2026-12-04 UTC. Status: implemented and qualified locally.

## Purpose and scope

An uploaded climate may represent a valley weather station miles from the watershed. Treating that station as the watershed centroid loses the station-to-watershed part of the PRISM gradient. Let a modeler choose the reference for an uploaded user-defined climate in Multiple spatial mode. Both reference choices need quality assessment, including the established centroid path.

The requested labels, default, ownership and help destination are recorded in the [decision draft](artifacts/20261204_contract_decision.md). The new choice applies to user-defined uploads that already support Multiple. A generated climate header can identify the CLIGEN parameter station even when the forcing represents another location. Extending the choice to generated datasets requires a separate applicability decision.

## Deliverables and acceptance

- A reviewed canonical contract and standalone checkpoint preceding implementation.
- An Advanced Options control whose selection reaches the upload, survives reload and is recorded with the resulting revision. Adjacent help opens the specific User Summary section.
- WEPPpy obtains comparable PRISM monthly normals at the selected reference and existing hillslope points. The same numeric inputs produce the same revision in either mode.
- Reproducible synthetic comparisons, including daily and breakpoint files, plus end-to-end readback of the climate actually consumed by WEPP. Record valid extremes, actionable quality warnings and explicit failures.
- A correctness review of the rendered control, request, persisted selection, resolved coordinates, generated daily records, WEPP inputs, fresh execution and climate report.

## Complexity and security

The implementation reuses the authorized upload, climate controller, PRISM service and revision writers. It accepts a bounded enum and reads coordinates from the uploaded file. The native change addresses the missing field separator reproduced by the initial probe. WEPPpy reads back each revised climate before publication, including when an older native writer is installed.

[Execution plan](prompts/completed/implementation.md) · [Tracker](tracker.md) · [Initial synthetic results](artifacts/synthetic-results.md)
