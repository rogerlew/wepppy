# Compare Tall Grass and isolate soil albedo in the outcrop sample

## Purpose and plan
Use a follow-up to the 38-site outcrop assessment to compare with a vegetated neighbor and test albedo sensitivity. Keep all 100 years, weather, initial water, geometry and reference cases fixed. Use the same /workdir/wepp-forest-rs study binary. Set PREV to the previous study scratch and D to a fresh private directory. Run the scripts in artifacts from the study checkout with the WEPPpy environment. Verify climate digests and input differences, daily records, ET components, outflow and water balance. Report annual means, site signs and daily differences. Rerun in a new D if needed.

## Progress
- [x] 2026-12-21 22:07 UTC. Traced PMET and alternative calculation.
- [x] 2026-12-21 22:12 UTC. Validated 474 simulations including the management control and two frost cases.
- [x] 2026-12-21 22:14 UTC. Published paired results, limitations and replay steps.

## Decision Log
Use bundled Disturbed key 71 and its lookup, plus a neighboring soil with only Tall Grass management. Use fixed and reported grades for full treatments. For the matched 20% comparison test soil albedo 0.05 and 0.35, bracketing dark and bright surfaces as sensitivity inputs. Hold PMET fixed within each comparison. Test without PMET separately where possible.

## Surprises & Discoveries
The PMET radiation multiplier is 0.77. The thermal calculation also reads soil albedo when frost is active. The study inputs disable frost. Only the Tall Grass soil supported the additional frost check with unchanged saturation adjustments.

## Outcomes & Retrospective
Daily PMET water outputs matched at both endpoints and the original salb. All 38 outcrops exceeded full Tall Grass neighbor runoff. Only 16 exceeded the management control. See the [report](../../package.md) for the decision.
