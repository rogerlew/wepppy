# Fork project route security review

Codex reviewed the local refactor against `4e3bad061` on 2026-11-30 UTC. This public route accepts optional bearer credentials and can replace an existing destination. Review priority was high.

| Surface | Evidence |
| --- | --- |
| Authorization and recovery | Source authorization precedes payload processing. Anonymous access and CAPTCHA checks precede destination admission. The focused recovery matrix exercises a denied destination access check with matching recovery evidence, then changes source, destination, principal, token class, owner snapshot, and completion state individually. Each mismatch preserves the denial. |
| Input handling | Request parsing preserves the strict Omni flag, other flag defaults, explicit target validation, source/target path separation, profile root checks, and webhook rejection order. Route tests cover JSON and form flags, invalid targets, and anonymous CAPTCHA handling. |
| Filesystem | Profile claim exclusivity, ownership checks, replacement lock checkpoints, retained-tree cleanup, and catalog invalidation keep their original order. Route tests inspect claim and namespace files, a preserved target on retention denial, and copied Ron bytes after replacement. |
| Queue and cleanup | Fork submission holds its original ExitStack through enqueue. The original exception paths, claim handoff and lease closure remain in the handler. Generated graph comparison verified three source-line changes. |
| Other surfaces | The diff introduces no secret, worker, deployment, or browser changes. The three archive handlers retain identical syntax trees. |

The scoped validation passed. Review found zero unresolved medium or high findings in the change. Evidence covers the tested route and local filesystem boundaries. [Validation tracker](../tracker.md)
