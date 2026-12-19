# Omni archive and restore security review

Independent review on Forest, 2026-12-19 UTC. Base 24a72efe8. High-impact change to project ZIP creation and destructive restore. The [earlier field test](20261219_recovery.md) demonstrated that the ordinary link-free baseline archived successfully and the completed native Omni project failed before ZIP publication.

## Scope and valid inputs

The Agriculture scenario on wrs-omni6024086d43 owns five shared aliases. Its contrast owns eight. Each is a relative link to a same-named baseline input. The producer in omni_clone_contrast_service.py defines the shared input names separately for each child kind. Optional absent entries and children with ordinary local files also occur. Fortran contrasts also share individual regular files by matching basename in the parent wepp/runs. The producer omits pw0.run and pw0.err. The ordinary archive API and its existing private vector-upload classification, storage budget and provenance checks also serve projects without Omni.

## Boundaries reviewed

- Count and inspect actual archived content once. Inspect shared aliases as metadata. Preserve source target bytes, directory modes, exclusions, sensitive-member checks, and the link-free project ZIP format.
- Accept only known producer-owned locations and derive each permitted target from that location. Validate present target type and the entire archive inventory before replacing the project. A supported alias cannot also own archived descendants.
- Restore ordinary project files before reconstructing aliases. Incoming destination selection must be independent of any links in the outgoing workspace. Keep protections for preserved archives, lifecycle files, provenance, query state and snapshots intact.
- On an ordinary same-project restore, translate only recorded source and loss identities that match the archived identities. The source generation and scientific bytes remain archived verbatim. Preserve protected NoDb content and receipts byte-for-byte on declarative restores.

## Implementation and findings

Reviewed project_rq_archive.py, _archive_omni_links.py and _archive_forest_receipts.py on the task worktree, including the [archive contract](../../../schemas/forest-native-contract.md#completed-omni-project-archives). The producer checks the original link spelling and writes only that text as a ZIP link. The consumer independently derives its destination from the clone slot. Both use complete ZIP member validation. Size assessment, retention classification and payload writing each consume the same link-separated walk. Ordinary parent payloads still pass through member-visibility checks. New link recognition excludes private attempt path components. Private ZIP quota, mode, sidecar/digest, lease and restore validation remain on the original path.

Restore uses lexical, run-relative destinations, rejects absolute and parent components, and applies existing archive exclusions. This preserves the distinction between a live alias and a restoring ordinary directory. Allowed live aliases lie under the removable Omni workspace. Restore walks the live project under the original lifecycle, privacy and disk-space checks before replacement. The inventory rejects absent, wrong-kind or duplicate source members, duplicate aliases, and members beneath an alias. Extraction materializes approved relative links after ordinary members. Legacy link-free archives do not acquire synthetic links.

**ARCH-01, medium, resolved.** The first integration called receipt translation after declarative protected-content prevalidation. That could rewrite protected omni.nodb before the final manifest check. The revised integration skips receipt translation on protected restore. The fresh fixture below passed the final protected-manifest check and retained the exact original NoDb and child receipt. No outstanding security findings in the reviewed change.

## Independent verification

- On Forest, canonical archive_rq and restore_archive_rq ran with UID 1000, GID 993 and umask 0022. The current Agriculture project ZIP wrs-omni6024086d43.20261219T081745Z.zip had 402 members, 13 aliases, four stat-tagged members and zero descendants beneath aliases. Python ZipFile.testzip found no corrupt entry. After deliberately removing the disposable contrast loss, restore reproduced all 81 WEPP HBP, TOML and Parquet SHA-256 values, all 13 link texts and their existing targets. Omni reported up_to_date.
- Replacing the baseline generation record with a new inode made the same project needs_run before archiving. Restoring wrs-omni6024086d43.20261219T081820Z.zip again reproduced the 81 hashes and 13 links. Omni still reported needs_run.
- A separate synthetic settled declarative fixture with matching parent and child receipts used the real protected manifest, archive and restore paths. Restoring declarative-0653ab11e8b1445dab9e982baf21e16c.20261219T081913Z.zip passed verify_protected and preserved the original parent NoDb bytes and child receipt.
- The focused regression cases in test_project_rq_archive.py cover ordinary file and directory aliases, legacy Fortran deck aliases and restoring a child-local directory over an existing alias. Tests in test_archive_forest_receipts.py cover replaced generation, loss, differing parent receipts and older ZIPs without inode metadata.

**Security verdict, 2026-12-19 08:19 UTC.** Approved the bounded Omni archive and restore change. The new live round trips exercised ordinary archive storage. The private retention path was reviewed in code.
