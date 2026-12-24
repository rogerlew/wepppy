# DHS-1 contract decision

Starting revision `410ae98791823db379b3bd5c055556aa51138202`. At 2026-12-24 16:36 UTC the operator explicitly requested this work package, the diagnostics-style panel, 0.1 slope intervals, lengths, count over 300 m and conditional OFE distribution. They authorized implementation, tests, contract review, commits and a PR with post-delineation map retries and unchanged outlet behavior. Implementation conformance pending.

## Boundary

This is an intentional change within the WEPPcloud delineation display. The durable domain decision is [Delineation results](../../../ui-docs/contracts/delineation-results.md). It supplements [shared controller behavior](../../../ui-docs/controller-contract.md#delineation-results) including page availability, existing Outlet behavior, event handling and presentation. The [map guide](../../../ui-docs/map-specification-and-behavior.md#phase-9-handoff-summary) reflects it. The channel map boundary, request authorization, CSRF, CAP, RQ, output scope and NoDb contracts are unchanged.

The incident exposed an unguarded GeoJSON read. Change only the absent-file result on the three authorized map reads in project_bp.py and watershed_bp.py. Share bounded waits in utils.js between channel_gl.js, channel_delineation.js, subcatchments_gl.js and subcatchment_delineation.js. The existing channel pass wait cannot establish availability of generated vectors. Remove the GL fallback's unconditional 1.5-second reload. Do not delay the server or retry unrelated errors.

Extend only the report/subcatchments fragment in watershed_bp.py and reports/subcatchments.htm, with a local helper if useful. Follow reports/channel.htm. Use existing hillslope outputs and actual MOFE segments. The supplementary panel must never make the original report depend on optional data. No mutation, selected-root change, new permission, model threshold, output schema, or new user setting. Existing success bodies and outlet behavior remain compatible. Security impact low. The correctness matrix covers real file reads, valid legacy and current data, absent and malformed data, stale events and user-visible results.

## Independent review

2026-12-24 16:39 UTC. Both independent reviewers approved the initial checkpoint before implementation. No high or medium findings.

- delineation_contract approved scope, security and error compatibility. Clarified separate pass and file budgets. Added reversed event order, late pass-one replacement and concurrent report success to the regression scope.
- statistics_contract approved authority, actual summaries, segment counts and optional state handling. Accepted tests for stale disabled and incomplete MOFE data, unavailable WEPP state, exact slope boundaries and preservation of the original report. Respect [hillslope clipping](../../../ui-docs/contracts/wepp-hillslope-clipping-contract.md) by reading the watershed length. Clipping behavior stays unchanged.
