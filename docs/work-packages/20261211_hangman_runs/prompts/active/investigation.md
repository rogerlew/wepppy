# Diagnose Hangman Kcb propagation and routing

## Purpose and context

Determine why the AgFields outlet result stayed identical after the Kcb edit and why two routing schemes stopped. The [tracker](../../tracker.md) identifies the production run, leaf jobs, timestamps and starting evidence. PASS files carry modeled hillslope water and sediment into routing.

## Progress

- [x] 2026-12-11 19:45 UTC. Retained both reports and reconciled December jobs with published scheme outputs.
- [ ] Audit effective Kcb and paired field outputs.
- [ ] Isolate each routing failure and evaluate build sensitivity.
- [ ] Record outlet evidence and conclusions for the project team.

## Milestones and acceptance

1. From the package's artifacts directory run `sha256sum -c SHA256SUMS`. Both attachments should pass. On wepp1 inspect the project identified in the tracker. Preserve the relevant configuration, management and coefficient tables, run files, source signatures, executable digests, logs and outlet checksums before replay. Use an isolated project copy and keep each attempt in its own directory.
2. Map edited plant names to generated plant identifiers across managements. Inspect the AgFields worker's execution directory, Penman–Monteith settings and the historical executable's coefficient lookup and defaults. Check all targeted fields for coverage. Replay a representative sub-field at 0.95 and 0.5 with the same forcing, executable and other settings. Record the actual file read, plant match, effective coefficient and differences in ET, runoff and PASS values. Trace those inputs through Concept 2 and compare daily outlet discharge on common dates. An unchanged series is a valid finding when the consumed inputs and fresh outputs explain it.
3. Recreate Concept 1 parent 1246 and capture raw stdout, stderr, exit code and output validity before text decoding. For Hybrid, recover or regenerate the materialized H181 PASS input, inspect the event and sediment components at the reported logical row, and identify where the negative value first appears. Inspect the original bytes and declared format. Run each case with identical input under the July and December binary pairs, retaining hashes and comparing differences at the first failing stage.
4. Record confirmed causes, unresolved cases and affected consumers in the tracker. For a repair, retain before/after evidence at the failed boundary and a fresh scheme-specific outlet artifact. Compare December results with the gauge over the same dates, with routing, upstream inputs and executable identified for each series. Record remaining calibration uncertainty.

## Surprises & Discoveries

The report displays a July Hybrid success while the December job log records a later failure. The parent and AgFields execution directories also differ in their available coefficient tables.

## Decision Log

2026-12-11 UTC. Preserve the published results and use isolated replays because replacing a scheme output would obscure the history needed to compare attempts.

## Outcomes & Retrospective

Intake established both immediate failure signatures. The coefficient actually consumed and any causal role of the executable change remain unresolved.

## HBP implementation milestone

- [ ] Enforce HBP capability and output selection before sub-field and watershed execution.
- [ ] Read, aggregate and write native HBP through watershed mode 2. Preserve component-aware flows and verify sediment mass closure.
- [ ] Exercise accepted and rejected inputs and all scheme workflows. Record native replay evidence.

2026-12-11 UTC. Roger specified watershed routing as the purpose of the combined HBP. The restart use case is outside scope.

2026-12-11 UTC. December-input H181 reproduction and the NSERL lineage check are complete. The first negative is the class load in enrich.for at OFE 15. See the [H181 trace and source comparison](../../artifacts/h181-sediment-root-cause.md). Aggregation validation must include the negative particle fraction in that same event.
