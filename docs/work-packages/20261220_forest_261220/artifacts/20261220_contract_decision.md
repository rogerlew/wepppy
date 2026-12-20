# Forest 261220 release decision

Base `43d3cf04d828694980a0b47e42675c8c1953bb30`. Implementation pending. The operator requested vendoring the release and notes, then explicitly removing 261219 while retaining its history. This is a release inventory change. The old selector would lead to missing binaries if retained in the presets or instructions.

[Forest installation](../../../schemas/forest-native-contract.md#installation-and-choices) controls the paired release. Apply that inventory to [WEPP Exec](../../../ui-docs/contracts/wepp-exec-version-selection-contract.md), [binary selection](../../../schemas/wepp-executable-selection-contract.md), [Builder](../../../schemas/project-owned-config-contract.md), [Palouse](../../../schemas/palouse-agriculture-mvp.md), [WEPP-WQ](../../../schemas/wepp-wq-contract.md) and [pollutants](../../../schemas/wepp-pollutants-contract.md). Publish the new operator link above the historical 1.3.0 entry under the existing [Usersum rules](../../../../wepppy/weppcloud/routes/usersum/specification.md).

Both new Palouse presets must resolve to 261220. Preserve other defaults, absent or empty optional state handling, legacy aliases and existing results. Under the existing [page availability rule](../../../ui-docs/controller-contract.md#page-availability), saved unavailable or malformed choices stay correctable. Reject execution with retired or unverified binaries. Never rewrite saved selections or substitute another engine.

Security impact is limited to replacing the trusted public executable and exact metadata digests. No changes to launch arguments, authority, paths, or runtime checks. Verify the archive against upstream checksums, both roles and their capabilities, rejection of tampered metadata, actual hillslope and watershed outputs, preset selection, retired inventory and both Help entries. Run focused and broad tests. Roll back by reverting the replacement together with the selection changes.

## Review and acceptance

Independent integrity and qualification reviews on December 20 UTC approved the scope. Both asked for a clear distinction between target and deployed inventory and stronger evidence for retired selections. Accepted both findings. The installation section marks verification pending and the linked summaries describe the target inventory.

| State | Expected evidence |
| --- | --- |
| Both 261220 roles present | Both Palouse presets and new selections resolve to the verified pair. Generate and inspect HBP and routed outputs. |
| Omitted, empty or legacy setting | Existing default and legacy alias rules still apply. |
| Saved 261219 in WEPP Exec or Builder | Retain the ID for correction. Preserve access to unrelated page content and archived results. Block unchanged and omitted reruns before cleanup. Explicit correction to 261220 succeeds. |
| Mixed pair, altered metadata or invalid choice | Withhold the option or reject execution without substitution. |
| Change log | Display 1.3.1 first. Keep 1.3.0 operator notes, scientific report and earlier history accessible. |
