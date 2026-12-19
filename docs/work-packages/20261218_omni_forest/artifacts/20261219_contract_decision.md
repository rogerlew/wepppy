# Omni execution refactor checkpoint

2026-12-19 UTC. Base 13b86da478aa23c2e834ea53a640eaa683d896a2. The operator directed implementation and refinement of Omni on Forest, with tests and live Forest validation and explicit avoidance of expensive duplicate checks. No numerical, privilege, deployment or legacy option changes.

## Delta and compatibility

[Forest native contract, Omni scenarios and contrasts](../../../schemas/forest-native-contract.md#omni-scenarios-and-contrasts) narrows the former exclusion. The omission is an application integration gap. The direct routing probe proves that no new model interface is needed. Add optional native completion information. Retain docs/schemas/omni-baseline-contract.md, omni-sbs-freshness-contract.md, wepp-executable-selection-contract.md, wepp-run-input-contract.md WRT-02, wepp-wq-contract.md, nodb-persistence-concurrency-contract.md, output-scope-contract.md and rq-response-contract.md. Keep existing UI access and independent ranking under docs/ui-docs/controller-contract.md and contracts/return-period-omni-scenarios-contract.md. No queue topology or parameterization change.

## Verification

High impact for worker file access. Exercise authorized source reads and reject mismapped hills, unrelated roots, stale attempts, linked output targets and unsupported selections. Check existing shared reads remain usable. Test actual child inputs, native outputs, skipped work, aggregate eligibility, failure and retry, real jobs and comparison results. Count launches and expensive reads. Compare to direct CLI results and retain a legacy control.

## Independent review dispositions

The cost reviewer passed the checkpoint. The security reviewer required explicit conflict prevention and admission identity before reset. Both requirements are now in the final contract paragraph. The following findings from four independent package reviewers are accepted for implementation and regression testing.

- **Cost**. Use compact attempts for comparisons. Check selected file identities at execution only. Avoid full generation, translator and HBP scans in nested loops. Skip the 60 second return-period wait on contrasts.
- **Scenarios**. Persist first writes to empty dependency containers. Merge batch and timeout metadata. Rebuild dependents of scheduled changes, finalize pooled children and preserve the agriculture rerun rule. Use existing scenario README generation.
- **Contrasts**. Use native completion instead of RedisPrep and README alone. Reject duplicate sidecar keys. Ignore stale loss in reports and use the actual stream-order control. Skip chemistry and generic project cleanup in contrast children. Account for agriculture without Disturbed and unsupported phosphorus ranking.
- **Security**. Check owned roots before lookup or cleanup and consume only derived selections. Pin queued work through publication. Preserve legitimate shared climate and watershed reads. Cover changed sources and concurrent requests.
