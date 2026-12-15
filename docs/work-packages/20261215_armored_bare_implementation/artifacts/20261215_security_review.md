# Security review of Armored Bare

## Metadata and triage

15 December 2026. AB-01. Security impact is high because the change extends the authenticated build-soils POST and RQ worker arguments. Independent read-only reviewer pilot_security reviewed the implementation and approved the bounded recheck at 22:00 UTC. Codex recorded the disposition and ran the tests. See the [separate contract reviews](20261215_contract_reviews.md).

## Surface checks and findings

| Surface | Finding and disposition |
| --- | --- |
| Valid projects | Missing settings default off. An omitted field retains the saved choice. Inactive and unbuilt runs no longer require an effective management map. Saved true cannot grant source or locale authority. |
| Authentication, session and permission | The existing run-scoped session and CSRF path remains in use. No new endpoint. Reject a submitted hidden or read-only control and reject a client visibility flag. |
| Input and output | Use the shared scalar decoder, reject malformed and conflicting repeated fields, and escape displayed status. A custom map cannot supply a different management under an unchanged class label. |
| Project files | Only numeric keys from the pinned table can identify a candidate base file. Validate the filename, content hash, header, MUKEY, COKEY, binding, component fetch, manifest and actual supplier. Missing fallback evidence cannot qualify. |
| Worker and rollback | High stale-publication finding addressed by sorted Landuse and Soils root locks, scoped cache clearing, admission signature comparison, current durable signatures, origin and explicit-edit checks. Rollback cannot claim ownership after a later selection. The submission recovery boundary covers batch setters and late enqueue failures. |
| Data integrity | Medium findings on source identity, missing state, fallback and early errors resolved. Preserve raw detection when falling back to STATSGO. Cover early errors with attempt status and reverse obsolete assignments on non-event builders. |
| Credentials, external access and supply chain | No new secrets, third-party dependency, production service, external calls, agent interface, executable path input, CI or deployment change. The model replay uses a pinned study executable in isolated scratch. |
| Observability and recovery | Saved request, last successful result and attempt are distinct. Existing logs and build status carry failures. Retry from current selections after correcting invalid evidence. |

## Validation and artifact observability

The [tracker](../tracker.md) records route, stale-worker, rollback, provenance, explicit selection, archive restoration and rendered UI tests. Route fixtures use test authentication and queue adapters. Private Blackwood reconstruction used real NoDb files, private Redis, detached readback, soil and management outputs, PMET and model results. The [project records contract](../../../ui-docs/contracts/armored-bare.md#project-records-and-recovery) defines ownership, retention and existing project access. No new exclusions. The canonical archive fixture checked named state, management, PMET, sidecar and failure records and byte restoration.

## Verdict and residual risk

Approved for local pilot implementation. No unresolved medium or high findings in the review scope. Production session, live RQ concurrency, Browse and Download access under deployment identities remain unqualified. A failed job can leave partial inputs and needs a fresh successful build. No production release approval.
