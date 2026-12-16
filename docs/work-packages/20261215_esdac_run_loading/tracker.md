# ESDAC run loading

All times UTC on 2026-12-16. See the [execution plan](prompts/active/implementation.md).

- 00:23 Confirmed the persisted profile on wepp1 had the six preset values, with two keys rewritten by legacy decoder substitutions. The cold reader rewrites canonical inputs too.
- 00:24:52 Saved a private backup, verified the original SHA-256 and exact preset under the soil maintenance and NoDb locks and removed only the redundant override. The NoDb timestamp changed. All seven soil files retained identical SHA-256 hashes, including the regenerated Parquet summary. A detached read returned the preset and a ready summary. No job or restart.
- 00:25 In the deployed web container, rendered runs0_pure.htm with the actual project context, both soil and WEPP forms and all six field names. The public anonymous URL presents verification. No claim of a signed-in browser check.
- Recovery requires comparing the backup with current state under the same locks. Preserve any later edits. Restoring the legacy keys on the old release would reproduce the failure.
