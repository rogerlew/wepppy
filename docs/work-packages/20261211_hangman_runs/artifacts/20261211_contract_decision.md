# HBP execution and aggregation decision

On 2026-12-11 UTC Roger authorized HBP for new AgFields runs and confirmed production uses the combined product only for watershed routing. Starting points were WEPPpy 02c7376a5 and wepppyo3 f0677d5. The durable requirements are in the [PASS contract](../../../schemas/pass-components-v3-contract.md#agfields-hbp-routing) and [weighted accounting ADR](../../../adrs/ADR-0018-agfields-weighted-pass-accounting.md#december-11-amendment-for-native-inputs).

Compatibility and regression plan: retain published outputs and persisted binary selections. Verify capability before changing run artifacts or starting any subprocess. Exercise missing, mismatched, legacy and supported binaries, mixed or absent raw sources, single and multiple contributors, and fresh output from all three routing schemes. Check the actual binary consumed by watershed mode 2, conservation across serialization and signed deposition. Kcb remains a separate investigation.

The December exception came from source validation before weighting. A replay using the retained July H181 residual inputs with the December hillslope binary completed without reproducing the reported negative concentration. An exact arithmetic cause requires the failed attempt inputs or a matching reproduction.
