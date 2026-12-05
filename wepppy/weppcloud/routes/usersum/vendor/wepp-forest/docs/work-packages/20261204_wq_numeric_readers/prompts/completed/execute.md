# Repair chemistry numeric reads

## Progress
Completed baseline replay, reader implementation, scoped native tests, both host smokes and matched-output qualification on Forest base 900618dea.

## Surprises & Discoveries
WP1's inline fertilizer control cannot probe database composition. Include a database selection and verify its output responds to composition.

## Decision Log
Repair the shared Forest library build used by both native roles. Preserve sentinel defaults, supported record syntax, units, and valid output bytes. Qualify a source candidate here. A dated binary release has separate gates.

## Outcomes & Retrospective
All 75 scoped tests passed. Thirteen valid decks retained all 117 output hashes, while all three original corruptions failed before daily chemistry. The ten-year p33 replay matched the qualified outputs. See the [verification record](../../evidence/results.md).
