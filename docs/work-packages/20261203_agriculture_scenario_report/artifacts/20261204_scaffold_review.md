# Specification and scaffold review disposition

Three independent agents reviewed the starting scaffold and specification read-only on 2026-12-04 UTC. The implementation owner incorporated the findings below. Runtime evidence belongs in the implementation reviews.

| Reviewer and priority | Finding | Disposition and verification |
| --- | --- | --- |
| Data, high | A period summary cannot supply annual runoff and sediment for matched years. | Accepted. The specification names the target-local annual table, volume, mass, area and formulas. Reconcile an annual cell and the unequal-area aggregate. |
| Data, high | Dated operations carry a product ID but lack crop identity. Forest uses multiple product grades. | Accepted. Follow each executed schedule and product row for N mass. Join to receiving crop and phase calendar for phase costs. Preserve annual cost if phase attribution fails. |
| Data, high | Varying coverage or conditioning on fertilizer events biases results. | Accepted. Keep agricultural support fixed within each compared measure, disclose coverage, and count completed crop area-occurrences including zero-N pulses. Missing WQ permits independent cost and physical sections. |
| Data, high | Seven chemistry files together are roughly 6.8 GB. | Accepted. Aggregate projected columns server-side for all six measures in one pass per target. Retain summaries for interactive edits. Measure the complete seven-target load and verify edits do not rescan. |
| Data, acceptance | Forest lacks treatments 221 and 222. | Accepted. Use Forest for ordinary seven-target validation and a separate verified pair for the worked example. |
| Access, high | Existing read authorization can admit public users. An owner flag alone cannot secure the price write. | Accepted. Check normal project read permission on GET. Use explicit parent editor authority, project lifecycle/write protection and CSRF on POST. Test actual public, private, team and protected states. |
| Access, high | A lock alone cannot preserve unrelated updates from stale controllers. | Accepted. Refresh under lock, reapply the price to fresh state on retry, test two writers and a second-session reload. Resolve uncertain save outcomes against durable state. |
| Access, medium | Old Unitizer objects can lack the category. An absent required management controller differs from an absent price property. | Accepted. Honor viewer overrides, derive an effective legacy currency basis without writing, test metric/US/mixed and print. Report missing required controller explicitly, keep eligible sections readable, and never create state on GET. |
| Workflow, high | The normal Omni summary appears only after a child runs. | Accepted. Put the one link in the parent Omni results area independent of summary-fragment visibility. Test base-only navigation. |
| Workflow, medium | Break-even can change meaning when reversing reference or varying tillage. | Accepted. Name the higher-rate treatment and compare like wheat phases. Wheat price is a voluntary local what-if for any reader. The printed threshold retains its direction on reference reversal. |
| Workflow, medium | Empty targets, print width and previews need explicit behavior. | Accepted. Use first usable child when base is missing, explain empty results, check actual prices, coverage and all seven scenario names and values in print. |
| Workflow, evidence | The USDA URL changes with every release. | Accepted. Record release date, price row and checked PDF digest in ADR-0164. |

All scaffold findings are resolved in the specification or execution plan. The remaining choices are ordinary implementation details. The three reviewers identified no decision requiring project-owner input.
