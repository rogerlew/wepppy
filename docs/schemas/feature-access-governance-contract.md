# Feature access governance amendment

Status: FA-01 with operator-directed results-sharing amendment FA-02, 2026-10-02 UTC; FA-02 independent correctness/security contract reviews passed; standalone ancestor `102c81066`. M1/M2/M3 are complete locally. M4 conservative maturity and PowerUser onboarding are implemented and locally validated. No deployment claim is made.

This document owns the FA-01 feature-access behavior and records the project maintainer's directions following the [implementation assessment](../dev-notes/feature-maturity-governance-implementation-assessment.md). The [governance policy](../../wepppy/weppcloud/routes/usersum/weppcloud/feature-maturity-and-release-governance.md), registry specification, ADR-0001 and auth contracts cross-link this bounded amendment. [ADR-0080](../adrs/ADR-0080-feature-access-governance-amendment.md) preserves its rationale. The [implementation plan](../work-packages/20261001_feature_access_governance/prompts/active/feature_access_governance_execplan.md) may not enter runtime milestones until the contract-first ancestor checkpoint exists. This document does not claim current runtime conformance.

## Full feature access for a provisioned account

On 2026-12-06 the maintainer authorized a persistent `full-feature-access` grant for the provisioned `dev-agent` account on all deployments, including Forest and production. The purpose is to test newly registered features using the same account and an existing, valid session or run token.

An administrator assigns the grant to a verified account through the audited feature membership workflow. The grant satisfies the membership requirement of every active, registered feature group, including groups introduced after token issuance. The evaluator reads current account and group state on each request. Removal or expiration ends this source of access immediately. Separately assigned memberships and existing role permissions retain their own effect. The audit record identifies the account, actor, grant or removal, reason, and its scope over current and future groups.

The key `full-feature-access` is reserved for this account grant. Registry entries declare their own feature groups. The migration creates the grant definition with no account memberships. A deployment administrator provisions its verified dev-agent account separately. Feature-specific maintainer roles and administrative operations keep their existing requirements.

The grant applies to grouped features. Each operation still requires its ordinary project access, token audience and action scope, current statement acknowledgment where required, writable state, supported backend and prerequisites. Service integrations retain their existing registrations. Provision by verified account ID in each deployment. A matching login name, email, role or token claim cannot create the grant. A registry addition requires no account edit or token reissue. [Implementation and verification](../work-packages/20261206_full_feature_access/package.md)

## Decision provenance and scope

Decision venue: user-agent conversation, 2026-10-01. Decision owner: the requesting project maintainer. The agent records the directions and assesses implementation implications; it does not independently grant access or define suspension criteria.

The approved directions concern read-only visibility of limited-access features for users without their entitlement, internal Batch/Culvert access, conservative maturity, single-maintainer group administration and maintainer-only OpenET/Batch operations. PowerUser suspension, reapplication and permanent revocation are explicitly deferred from this scope. FA-02 resolves result sharing: internal/publication-embargo status limits feature operation, not distribution or inspection of outputs from permitted use. No deployment, account mutation, token rotation or feature activation is included in this documentation change.

## Public project visibility and action permissions

[DM-01 project developer mode](project-developer-mode-contract.md) is a bounded project-parameter policy, not a limited-access registry feature: exact Dev membership is required only to activate it; ordinary authorized parameter submission/execution then follows persisted project mode, and clones inherit it. This operator-approved distinction does not grant any other feature entitlement or alter ordinary project authorization. DM-01 is implemented and locally validated; its contract links the evidence and deployment status.

Only features with limited access become read-only for callers who lack that feature's entitlement. On a public project, those callers can inspect the feature's existing state/results, including Omni Contrasts and derived PATH-CE outputs, but cannot activate, configure, acquire data for, execute, retry, delete or otherwise mutate that restricted feature through UI or direct endpoints. Publicity does not grant restricted-feature entitlement.

**Scope clarification, 2026-10-01:** anonymous project creation and existing anonymous functionality remain unchanged. FA-01 does not introduce a project-wide owner/writer gate, creator credential, legacy ownerless-run migration, recovery process, new login requirement or different ordinary public-editing policy. Existing ordinary project authorization remains the baseline; feature entitlement is an additional check only for a limited-access operation or protected data surface. Existing explicit project `readonly`, run/resource, CAP, scope, CSRF and capability checks still apply where they already apply.

Rationale: the operator requested read-only access to otherwise unavailable features, not read-only public projects. The earlier broad writer/anonymous-creator proposal exceeded that scope and is withdrawn. The absence of historical creator proof is not a blocker for this amendment.

A newly exposed inspect-only restricted-feature view must read retained state/results without initializing the feature, acquiring external data, executing new restricted analysis or enqueuing work. Missing optional feature state is shown as not yet available. Preserve ordinary anonymous page/session/query/cache behavior; do not turn this feature-level read-only rule into a prohibition on all existing request side effects. Capability/backend limits may explain an unavailable action but cannot erase retained readable results.

FA-02 decision, 2026-10-02 UTC: the maintainer explicitly permits broader sharing of results generated by permitted users. Internal/publication-embargo labels govern who may operate the feature; they do not impose a separate read entitlement, onward-sharing veto or inherited embargo on outputs. Public project results may be inspected by anonymous viewers under the existing endpoint rules. Sharing does not confer activation, configuration, acquisition or execution rights. Existing private-project, private grouped-resource, credential, root-only-file and account/audit protections remain; this decision does not make private resources public. No new sharing UI, sharing credential or universal D-Tale login requirement is introduced.

## Batch and Culvert are internal workflows

Batch Runner and Culvert Runner are internal. Their registry entries already say `internal` with reason `compute`; the work is to reconcile actual admission and data-access behavior, not merely relabel the entries.

PowerUser status alone must not confer internal action permissions. Public-project read-only visibility is a separate decision from authority to submit a batch or invoke restricted services. Private grouped data must follow its approved access scope; the current broad privileged-user token path requires reconciliation.

Culvert's existing long-lived integration JWT must be handled as an explicitly authorized service principal. Do not turn it into a human group membership or invalidate it as an incidental part of adding groups. Record the integration's owner, purpose, authorized operations, credential identity and validity/revocation arrangements without recording the secret bearer token.

There are two different credentials in the current design:

- Operation credentials require the scope for each operation. The inspected client credential carries only `culvert:batch:submit`; deployed identity, lifetime and limitations are recorded in the registration section below.
- The API returns a separate seven-day `browse_token` for one batch UUID. It has `token_class=service`, `service_groups=culverts`, a `jti` and a batch-bound `runs` claim. It is not the long-lived submitting credential and does not gain polling rights merely from being returned by submission.

The reconciliation covers submit, retry, finalize, polling, cancellation, browse and download individually. Human group membership does not mint or delegate the submitting service credential. Existing service scopes and resource claims remain independently required. The registration below binds the inspected integration identity and operations; renewal requires an explicit operator-maintained credential record. Do not mint new identities, narrow scopes, rotate credentials or change lifetimes in this package without a separately recorded operator decision.

Sources: [token specification](../dev-notes/auth-token.spec.md), [agent API contract](rq-engine-agent-api-contract.md), [Culvert routes](../../wepppy/microservices/rq_engine/culvert_routes.py), and [browse auth contract](weppcloud-browse-auth-contract.md).

### Culvert client registration and compatibility

Operator-authorized automatic renewal (2026-10-26) follows [Culvert JWT renewal](culvert-jwt-renewal-contract.md): the registered identity and submit scope remain unchanged; operator-maintained registration is stable across fresh jti/expiry values. This renewal mechanism was deployed and validated through systemd and the live Culvert worker on 2026-10-26 UTC.

The operator identifies `culvert-web-app` at `/workdir/Culvert_web_app` on `wepp2` as the authorized integration; it targets `wepp.cloud`. Current configured operation credential: `sub=culvert-batch-submit-90d`, audience `rq-engine`, service class, `service_groups=culverts`, scope `culvert:batch:submit`, no run claims. Preserve this independently registered service identity without human membership or a new per-batch operation claim. Register the subject/audience/service-group combination through operator-owned configuration tied to this integration key; normal signature, expiry, revocation and operation scopes remain mandatory. Credential renewal/subject changes require explicit registration maintenance, never arbitrary self-registration from JWT fields. Retain existing classless compatibility only for an explicitly registered legacy shape, not every scope-bearing token.

The observed client submits, polls in the server's existing `open` polling mode, and downloads with the returned batch-bound browse token. Its configured operation token does not authorize retry/finalize (`culvert:batch:retry`) or authenticated polling (`rq:status`); group changes do not add those scopes. Keep server retry/finalize/cancel paths compatible with independently authorized credentials that already carry their required scopes. Do not replace open polling globally in this package.

Read-only verification on 2026-10-01 found the configured token signature matches wepp1's rq-engine validation keys but normal validation rejects it as expired (expiry 2026-09-01 20:38:14 UTC). This existing operational problem is separate from group-policy design: never bypass expiry or silently rotate the token. Renewal and a successful live workflow are prerequisites for claiming integration acceptance/rollout, not grounds for broadening the scope of this documentation milestone. Non-secret fingerprints and environment evidence live in the active package; raw credentials never do.

## Maturity remains conservative

Choose the least optimistic accurate maturity supported by evidence. The multi-OFE override must not raise an Experimental configuration to Preview merely because it uses multiple OFEs. In particular, the declared Experimental status of `reveg-mofe` and `reveg-10m-mofe` must be preserved unless separately promoted on evidence.

Rationale: representation choices do not establish scientific readiness. This is not permission to rank all five labels numerically: Internal is an access/release state, and Deprecated is a lifecycle state. An override must not erase either restriction or lifecycle information by applying a universal Preview label.

Implementation must amend the registry override specification and its tests before or with the approved implementation sequence; do not change scientific model parameters as part of this labeling correction.

## One maintainer administers auditable groups

Replace the dual-reviewer workflow with a single authorized maintainer's group membership decision. The intended operation is simple: add or remove a named person from a bounded group, record the reason, and retain who performed the change and when.

The minimum audit event identifies the acting maintainer, affected user, group, effective feature/action scope, action, reason and timestamp. Preserve addition, removal and scope-change history. Keep any applicable review or expiration information, but do not invent a mandatory default lifetime merely to populate a field.

Membership does not grant Dev, Admin, Root or unrelated private-project access. The group defines the bounded capability; existing run and service checks still apply. Changes to group scope also require an attributable reason and timestamp because they change members' effective access.

Use one explicit administrative decision rather than two reviewer roles, two role-specific attestations, a mandatory reviewer queue or a new approval hierarchy. A web request form may be added if it helps actual users, but is not a prerequisite for the maintainer to record a grant. Existing onboarding and record-retention obligations must be reconciled without reintroducing dual approval.

Rationale: the project does not have staffing for a multi-role review process. The required control is attributable, reasoned, retrievable access history with bounded grants.

## OpenET and Batch operations remain maintainer-only

OpenET actions remain limited to the requesting project maintainer because of API constraints. Batch Runner actions remain limited to that same maintainer because of computational limits. These are specific-person restrictions, not a grant to every Admin, Dev or Root account and not an open collaborator cohort.

Enforce these restrictions through separate feature-specific access groups for OpenET and Batch Runner. Initially, the requesting maintainer's account is the sole member of each group. Authorization checks group membership; they must not special-case the maintainer's user ID or email, or substitute an Admin/Dev/Root role check. The operator identified `rogerlew@gmail.com` on every deployment. Resolve that exact account in each deployment only to initialize these memberships; IDs are environment-specific. Do not hard-code the email or ID in request authorization.

Public read-only feature views do not authorize OpenET acquisition or Batch creation/execution. Membership additions, removals and group-scope changes use the same reason-and-timestamp audit trail as other internal feature groups. This group-based restriction was explicitly confirmed by the operator on 2026-10-01: the initial audience is one person, while the enforcement mechanism remains ordinary scoped group membership.

Future expansion requires an explicit recorded access decision. No automatic expansion results from PowerUser self-promotion or a broad technical role. Emergency/maintenance exceptions, if needed, must be explicitly reconciled with existing operator access rather than silently assumed.

## Deferred PowerUser lifecycle

The ratified policy contains broad grounds: protecting reliability, storage, compute capacity and scientific integrity; prior misuse or unresolved compliance concerns; and consequences for failing agreed consultation expectations. It does not specify concrete suspension criteria, decision evidence, notice, duration, reinstatement or the interaction with automatic PowerUser reapplication.

The operator explicitly deferred PowerUser suspension, reapplication and permanent revocation on 2026-10-01. These are not prerequisites or acceptance conditions for the current self-service and group-access work. Do not add suspension states, reinstatement flows, permanent-ban flags or new denial criteria in this scope.

Current PowerUser scope is initial onboarding, versioned acknowledgment, automatic approval and idempotent handling of duplicate submissions or users who already hold the role. Duplicate submission is not a reinstatement workflow. Preserve existing administrative role controls; this increment does not promise durable suspension or permanent revocation enforcement against future self-service requests.

Rationale: deliver the requested onboarding and auditable group access without expanding into an unagreed account-sanctions lifecycle. Scoped group membership removal and its audit history remain in scope; existing token revocation mechanisms and the Culvert credential reconciliation are separate from the deferred PowerUser lifecycle.

## Authorization composition

The implementation must expose separate decisions for `inspect`, `act` and `manage_membership`. An action includes a semantic restricted-feature mutation regardless of HTTP verb: module enable/disable, configuration writes, acquisition, upload, analysis execution, retry, finalization, cancellation or deletion. Reading, querying, rendering, downloading, packaging or exporting retained outputs follows resource read/sharing permission and the existing endpoint checks. Generating a report/export that actually invokes restricted model/analysis execution additionally requires that feature's action entitlement; formatting retained results alone does not. A safe HTTP verb does not exempt a real restricted action.

| Surface/principal | Inspection | Actions |
| --- | --- | --- |
| Public ordinary project; anonymous or ungranted viewer | Existing ordinary reads; all limited-feature retained views/results are inspectable | Existing ordinary actions unchanged; deny restricted-feature actions without entitlement |
| Private ordinary project | Existing project read authorization required | Existing project authorization plus feature permission for restricted operations |
| OpenET or Batch human caller | Public inspection as above; private Batch grouped data requires its workflow group | Current corresponding group membership required, including for Admin/Dev/Root |
| Culvert human caller | Private grouped data requires Culvert workflow group; no new anonymous Culvert root is created | Current Culvert group plus applicable existing resource/scope requirements |
| Omni Contrasts | Existing project/resource read permission; no contrast group required to inspect shared outputs | Dev/Root legacy entitlement or current contrast group, plus existing project/backend/prerequisite constraints |
| PATH-CE / AgFields | Public inspection of retained results; private project read access | Dev/Root legacy entitlement or current feature group, plus existing project/capability constraints |
| Authorized Culvert service | Existing batch-bound browse credential remains sufficient for its existing artifact surfaces | Registered integration's existing verified credential and required operation scopes; no human-role requirement |

`batch_runner` and `culvert_runner` groups are workflow scopes. Their private grouped roots are admitted by the corresponding group and checked against the requested workflow/resource identifier, not by the PowerUser role. This does not grant access to unrelated private ordinary runs. Ordinary run children continue to apply their existing owner/resource boundaries. The current Batch public-base-run read exception is preserved; Culvert has no new public-root switch in this increment.

The default legacy operational path for Omni Contrasts, PATH-CE and AgFields is preserved, with additive group access. For OpenET, Batch and human Culvert workflow access, group-only behavior replaces broad role gates. Existing unrelated administrative powers and Root-only sensitive-path checks are unchanged. Group membership cannot override readonly, backend, capability or required token scopes.

Do not strengthen the general `authorize()` helper or create owner proof as part of FA-01. Preserve existing public and anonymous functionality, collaborator management and ordinary fork/archive/export behavior. Add a conditional entitlement check when a shared endpoint actually performs a restricted-feature action, operates on an internal Batch/Culvert workflow resource, or accesses a private grouped resource. Reading/copying shared results does not itself require feature-action entitlement. Merely having a restricted mod on an ordinary project is not a reason to lock the entire project. Feature groups never confer Root/account administration or unrelated private-run access.

PATH-CE action permission remains required to run PATH-CE. A composed operation that activates or executes Omni Contrasts also requires the contrast action permission. Merely consuming existing contrast results as inputs does not require contrast action entitlement. No group silently grants another group or auto-enables a dependency; administration must distinguish an execution dependency from read access to retained inputs.

## Registry representation

Retain `min_role` as the legacy role audience for compatibility. Add internal-feature metadata `access_group` (stable group key) and `access_mode` (`role_or_group` or `group_only`). Every Internal feature and Internal interface configuration must declare its group, provision it through an account migration, and include it in the auditable administration scope. New Internal entries use `group_only`. The Palouse interface and standalone WEPP-WQ editor have separate groups. Technical roles alone cannot authorize either. Reject unsupported modes, empty group keys, and group mode without an explicit group key. The static registry loader does not query the account database.

Initial mapping: `openet_ts`, `batch_runner`, and `culvert_runner` use matching group keys and `group_only`; `omni_contrasts`, `path_ce`, and `ag_fields` use matching group keys and `role_or_group`. Initially only the designated maintainer belongs to OpenET and Batch groups. Other memberships require an explicit recorded decision; do not infer membership from role, project affiliation or JWT `groups` claims. The existing Culvert service integration is admitted separately.

An internal feature still declares `min_role: dev` for its legacy metadata, but this field does not bypass `group_only`. `menu_min_role` governs disabled name discovery only and does not authorize actions or access to private resources. Public inspection uses this contract rather than the legacy menu/action audience. Registry order, labels, backend ownership and locale/capability contracts stay unchanged.

For the existing `multi-ofe-is-preview` rule, the effective result is Preview for declared Stable or Preview configurations. Declared Experimental, Internal and Deprecated remain unchanged. This finite rule preserves the caution introduced by multiple OFEs without treating maturity/access states as a numeric ranking. No config or model parameter changes are included.

## Account records and atomicity

Use the existing SQLAlchemy account database and Alembic migrations. The initial logical records are groups, current memberships, append-only access events, and versioned onboarding acceptances. No multi-stage request/reviewer model or new service is required.

Groups have a stable key matching registry metadata, a label and an active state. Membership identifies group and canonical user ID, has a unique current `(group_id, user_id)` association, and can carry optional review/expiration dates. The event history records every add/remove/change with actor, affected user, group, effective feature scope, reason and server UTC time. A membership with a review date alone stays effective until changed; an actual expiration ends admission at that instant. No automatic lifetime is imposed.

Persist membership changes and their audit event in one transaction. Reject blank reasons and unknown users/groups; an already-satisfied add/remove is an explicit idempotent no-op, not a second grant. Preserve actor/subject identifiers and event scope snapshots even if a user/group is later removed; do not cascade-delete history. Apply existing award-related retention obligations through the maintainer's retention process, not a new fixed cleanup timer.

Onboarding acceptance identifies user, statement kind/version and accepted UTC time. PowerUser acceptance and role assignment are one transaction, including the automatic decision/rule and approval time. The two required boolean answers must both be true; user ID, target role and approval rule are server-owned. Legacy PowerUsers keep access with legacy provenance rather than fabricated training. Group membership may be assigned before the user acknowledges the internal statement; group-based protected actions require that acknowledgment. Preserved legacy operational-role paths do not acquire a new onboarding gate.

The operator assigned feature-group membership administration to the explicit Admin role. An active Admin may view membership records and decision history and add or remove members. The designated initializer also requires an active Admin account. Require Admin at the membership POST and recheck the actor’s active account and Admin role in the write transaction. This gives the people responsible for these decisions one place to review and record them. [Interfaces Admin menu](../ui-docs/contracts/interfaces-admin-menu.md) An administrator may manage groups without thereby receiving group-protected execution access. Introducing delegated group administrators is outside this increment. Mapping groups to features is registry-controlled; a UI cannot create arbitrary capabilities by naming a group. Group definition/scope changes must be accompanied by a recorded maintainer decision.

## Tokens and admission timing

Principal resolution is token-class aware. A verified user token identifies its canonical account under the user-token contract. An authenticated session supplies a canonical `user_id` only through a verified human identity binding; session `sub`/`session_id` is never an account ID. Anonymous sessions remain anonymous; existing ordinary actions and public inspection need no new account resolution. Query current membership for protected human operations. JWT `groups` is informational; a stale token cannot retain a removed membership. Do not cache mutable membership in process-wide registry caches. Require existing JWT signature, audience, expiry, revocation, scope and run/session checks first. Do not treat service/MCP `sub` values as database user IDs unless their existing contract explicitly establishes that identity.

For restricted admission, session credentials derived from service/MCP tokens retain verified origin and resource limits; numeric `sub` or conversion to `token_class=session` creates no human group entitlement. Ordinary anonymous/session admission and existing scope bundles/TTLs remain unchanged. New derivatives carry signed `feature_access_principal={version:1,kind:human|integration|anonymous,id:<canonical ID or null>}`, populated only by trusted issuer adapters, never request payloads. This metadata is not a grant: live membership and existing resource/scope checks remain required. A legacy session may establish human origin through its own valid, non-tombstoned SID and live Flask session payload using existing identity resolution. Without that binding, require authenticated refresh/original user credentials for a restricted operation; do not invalidate the token for ordinary functionality. A session ID is never an account ID. Trusted command-bar MCP identities resolve via Flask-Security `fs_uniquifier`; trusted admin-run-token delegation resolves the originating canonical User ID. An independent integration ID must match the operator-owned registration described above. Unknown provenance is denied for restricted admission only.

Token class alone does not establish an independent service principal. Human-delegated credentials, including existing `admin-run-token:<user_id>` service tokens, retain a verified originating human binding and require that account's current membership for group-protected admissions, in addition to their resource/scope checks. Do not infer the binding from an arbitrary subject string; verify it against the inventoried trusted issuance contract. The independent Culvert integration and its returned browse credential keep their separately authorized service path. Inventory every service/MCP delegation and conversion before changing its boundary; no blanket service-class exemption and no new group right follow from conversion. Unrelated run-token minting permissions and TTLs remain unchanged.

Current membership applies to both user tokens and verified human-derived session tokens on private grouped reads and protected actions. Session resource claims are additive, not a membership exemption. Check the private Batch session bridge and consumers; neither an Admin/Root role nor an old session preserves removed group access. Preserve the public Batch read exception and separately authorized service path. Do not add new accepted token classes to existing endpoints.

Removal or expiration affects subsequent protected admissions. Jobs already admitted may finish; this increment neither cancels running/queued jobs nor adds worker-side permission rechecks. Their later reads obey the read policy. New retries, finalizers or submissions are new admissions. Explicit token revocation remains independently effective under current token contracts. No credential TTL changes are part of FA-01.

Membership-store failure returns an explicit unavailable response for an operation requiring membership; it must not grant access by falling back to PowerUser/Admin/Dev. Public retained-result inspection that needs no membership decision remains available under its existing read authorization. Preserve normal error envelopes (`rq-response-contract.md`) and existing CSRF/origin protections.

## UI and backend obligations

The Profile page provides the short PowerUser statement, the two yes/no answers, and current status. Submission is authenticated, CSRF-protected and idempotent. It does not allow selecting another account or role. Existing internal-group controls and private grouped-data protections must be ready before this form is enabled for general users.

An administrative group page provides membership add/remove with a required reason, optional review/expiry fields, and history. It does not expose other users' audit notes to public viewers. Users can inspect their own group status and complete the internal acknowledgment without a second maintainer approval.

After a successful current-version internal acknowledgment response, Profile
must immediately replace the acknowledgment checkbox and submit button with
“You have accepted this version.” Update any displayed current-membership
acknowledgment status in place. No refresh link or second click is required.
The confirmation remains accessible as a focused, politely announced status.
Only a confirmed successful response permits this transition; failed requests
retain the form and a retryable error. Already accepted versions render the same
confirmation on initial load. This removes an unnecessary follow-up navigation
after a completed save; it does not change consent, session/CSRF requirements,
statement versioning, PowerUser requests, or administrative membership forms.
The October 11 feedback amendment is implemented and verified locally; deployment
is tracked separately.

Restricted-feature renderers and dynamic sections must distinguish readable from actionable state. Disable or omit mutation controls with a clear reason, preserve accessible labels, and enforce the same denial server-side. Disabled JavaScript is presentation, not authorization. Newly exposed inspect-only restricted-feature reads must not initialize their optional controllers or execute restricted scientific analysis; unrelated anonymous functionality is unchanged.

The complete surface inventory must cover direct actions and retained-result delivery through browse/download, query-engine/MCP, exports, archives, forks, child-run URLs and orchestration reads. Shared results remain readable regardless of feature maturity or internal reason. Mixed bundles and queries still obey existing resource privacy, sensitive-file and containment boundaries. Remove feature-derived read gates after the FA-02 checkpoint; do not lock a project merely because it contains a restricted feature.

## Protected-data classification and mixed delivery

FA-02 supersedes FA-01's feature-derived data embargo. The heading is retained for existing links. Omni Contrasts files, contrast child runs, raw feature state, PATH-CE outputs, reports, catalog metadata, exports, ZIPs and cached table representations are not read-restricted merely because they originated from an internal or publication-embargoed feature. Normal resource visibility and sensitive-file rules determine who may read them. Feature-group removal ends future restricted actions; it does not retract already shared results.

On public projects, retain readable contrast/PATH-CE listings, selectors, reports, queries, downloads and D-Tale representations under their existing transport requirements. Do not add group-based result redaction, hide contrast catalog entries, or require login solely because the feature is internal. Never use this sharing permission to bypass private run/grouped-resource authorization, root-only files, credentials, account/audit privacy, token scope or filesystem containment.

Fork, archive, restore and export keep ordinary sharing behavior and existing admission. No contrast-lineage marker or blanket contrast-child fork rejection is needed to enforce FA-02. A copied result does not carry a feature embargo. Restricted operations on the destination still require the operation's feature entitlement; ordinary baseline modeling is not restricted solely by a contrast-child path or ancestry.

Open job polling preserves its existing admission mode and lifecycle/status/progress/queue/result shapes. Remove FA-01's contrast/PATH-CE-only recursive redaction; feature membership is not a read gate for shared results. Existing error sanitization, private-resource protections and sensitive-data exclusions remain. The [RQ polling contract](rq-response-contract.md#fa-02-shared-job-results-specified-implementation-pending) owns this result behavior.

Generic action routes, including legacy and composite child aliases, must gate the restricted operation actually performed. Public retained views are observational: no optional feature initialization, external acquisition or new restricted scientific execution merely to inspect state. Existing ordinary query/cache/export behavior remains. Report rendering from retained outputs is permitted; executing restricted analysis behind a report or export endpoint requires action entitlement. Preserve current private Batch/Culvert workflow boundaries and the registered integration path.

Reassess M3-S04 (arbitrary SQL file access) and M3-S08 (cached D-Tale access) against actual resource privacy and containment. Public contrast-result sharing is expected behavior, not an exploit. Access to another private resource or credentials remains a separate defect; this amendment neither waives it nor authorizes a DuckDB upgrade or a new service-authentication design.

S04 containment binds only resolved catalog sources into the query connection,
then disables DuckDB external access and extension auto-loading before caller
expressions execute. Vector sources enter through a trusted Arrow/WKB adapter.
`ST_Transform` is excluded because PROJ can read grid paths outside DuckDB's
filesystem setting. S08 containment labels every internal D-Tale load with the
current resource visibility. Public datasets retain anonymous downstream views;
private datasets require a short-lived launch ticket and scoped HttpOnly cookie,
are omitted from global lookup/enumeration, and pass their scope to derived
datasets. Private overlays may remain in D-Tale's process-global GeoJSON
registry, but its lookup/list boundary requires the same live viewer capability
and observes public-to-private visibility changes; anonymous/global lookup does
not expose them. Each private request rechecks credential expiry/revocation and
current run or feature-group authorization.

QE-AUTH-F1-20261110 accepted 2026-11-11 (implementation pending):
[query HTTP access](query-engine-http-access-contract.md) narrows the preserved
HTTP behavior to authorized canonical resources and authenticated POST forced
activation. Normal public/legacy ownerless retained-result reads and authorized
cache preparation remain allowed. Private grouped admission, PCV-01 read grants,
restricted feature-action rights and ordinary editing policy are unchanged.
Neither the feature-sharing language here nor public query access waives the
HTTP target/scenario containment or existing SQL-expression restrictions.

## Remaining implementation checkpoint

Runtime work follows the reviewed milestone-zero checkpoint and requires the bounded restricted-feature surface/state matrix, deployment-specific resolution of `rogerlew@gmail.com`, and the redacted Culvert integration inventory. The operator has excluded a new public-run writer/anonymous-creator boundary. These are explicit milestone-zero inputs, not permission to invent identities or silently alter supported workflows.

Independent correctness and security reviews of the prepared plan and findings disposition are recorded in the [review artifact](../work-packages/20261001_feature_access_governance/artifacts/2026-10-01_contract_reviews.md). The completed milestone-zero matrix passed independent correctness/security review; see the [final disposition](../work-packages/20261001_feature_access_governance/artifacts/2026-10-01_m0_reviews.md). Record the accepted ancestor in the package tracker before runtime work. The operational single-maintainer group decision is distinct from repository engineering reviews. PowerUser suspension, reapplication and permanent revocation do not block this increment. The FA-02 sharing decision supersedes the earlier reserved result-embargo exception. Prepare and independently review its contract checkpoint before reconciling M3 code; retain earlier reviews as evidence of the policy they assessed.

## FA-01 web transport checkpoint

These routes are the milestone-zero reviewed transport target. Milestone two implements group administration and internal acknowledgment; PowerUser self-service remains gated on later milestones. Paths are Flask-relative; external requests use the configured site prefix, normally `/weppcloud`. Retain the existing `/profile` authentication behavior. New mutation endpoints require authenticated session cookies, standard CSRF validation and `application/json`; they do not accept bearer-token authentication as a substitute for the browser boundary.

| Method / path | Request | Successful response |
| --- | --- | --- |
| GET `/profile` | Existing authenticated profile request | Existing HTML augmented with current-user PowerUser state, current internal statement/version and own group status; no other users' audit reasons |
| POST `/profile/poweruser` | JSON `needs_poweruser: true`, `accepts_training: true`, `statement_version: <currently presented version>` | HTTP 200, `message` and `result` containing `status: granted`, `role_changed` boolean and accepted `statement_version` |
| POST `/profile/internal-access/acknowledge` | JSON `accepts_training: true`, `statement_version: <currently presented internal version>` | HTTP 200, `message` and `result` containing statement kind/version and `changed` boolean |
| GET `/admin/feature-access` | Authenticated Admin | HTML group definitions, membership/status and append-only event history; no secret token material |
| POST `/admin/feature-access/memberships` | Authenticated active Admin. JSON operation `add` or `remove`, canonical integer `user_id`, registered `group_key`, nonblank `reason`; add optionally includes UTC `review_at` / `expires_at` or null | HTTP 200, `message` and `result` containing `user_id`, `group_key`, effective `member` boolean and `changed` boolean |

POST success uses the synchronous `message`/`result` convention in the response contract, not legacy `Content`. Errors use `error.code`, `error.message` and human-readable `error.details`, with no traceback/account-secret disclosure. Unknown fields are rejected, so a client cannot inject actor, target role, approval rule, statement text or user ID into current-user acceptance. JSON booleans are strict; strings and omitted/false answers do not grant access. Statement text/version is server-owned and shown before acceptance.

Stable endpoint errors: 400 `validation_error` for invalid body, fields, answers, identifiers, reason or timestamps; 401 `unauthorized` for absent authentication; 403 `forbidden` for membership changes requested by signed-in users without Admin; 409 `statement_version_conflict` for a version different from the presented current statement; 503 `feature_access_unavailable` for unavailable required persistence. Existing CSRF middleware errors remain canonical; do not exempt new endpoints. Unknown target users/groups use a 400 validation response visible only to an authorized Admin. Every 5xx response includes `error_id`, with server-side traceback/error context tagged by that ID; sanitized client errors do not suppress operator evidence. No partial membership, acceptance, role or audit commit may accompany an error.

Repeated acceptance of the same version does not duplicate its acceptance record. A successful PowerUser request still ensures the role is currently assigned in the same transaction; `role_changed` reflects actual role presence, never merely an old acceptance row. Do not return `status: granted` if the role is absent. This adds no suspension/reinstatement state or durable revocation rule. Existing PowerUsers retain their role without fabricated legacy acceptance; an explicit current acceptance can be recorded without a second role grant. Repeated add with the same effective membership and metadata, or remove of an absent membership, returns `changed: false`. Adding with conflicting metadata to an active membership returns 409 `membership_conflict`; use an explicit reasoned remove/add to replace it. An expired membership may be re-granted by add with a future expiry or no expiry and a new audit event. A review date alone never expires membership. Past expiry on a new/re-granted membership is invalid. Remove accepts no add-only date fields. Membership and event changes remain one transaction.

New endpoints do not mint Culvert integration credentials or add Culvert scopes to general profile tokens. The initial human Culvert operation path uses explicitly operator-issued user credentials with the existing operation scopes and current group membership, with the deployed submit-only service path recorded above. Public inspection requires neither these endpoints nor an internal acknowledgment.

## Milestone-one implementation status

The additive account models/migration, six registry access mappings and shared
transactional store/evaluator are implemented under the accepted ancestor
`d3639f970`. [Feature access records](../dev-notes/feature-access-records.md)
documents trusted adapter inputs, transaction ownership, migration backup/readback
and history-preserving rollback. Milestone one did not wire route authorization, initialize memberships, expose
UI, assign PowerUser roles or deploy the migration.
Subsequent milestones must still prove end-to-end conformance to this contract.


## Milestone-two implementation status

Milestone two implemented Root-gated group administration and current-user Profile acknowledgment. The subsequent Admin role change was implemented and verified locally on December 4, 2026. The statement version is `internal-2026-10-01`, using the
policy's Internal Collaborator Onboarding text without adding a second approval.
Membership and its effective status are committed/read in one transaction;
inactive-account pre-grants remain ineffective. The explicit initializer resolves
the designated email per deployment and atomically records both sole-maintainer
groups, refusing conflicting existing decisions. See the
[operator and developer guide](../dev-notes/feature-access-records.md#group-administration-and-profile).
Feature action/data endpoint enforcement remains milestone three; neither this
UI nor acknowledgment enables general PowerUser onboarding or certifies rollout.

## Milestone-four implementation status

The runtime treats `multi-ofe-is-preview` as a Preview ceiling: declared Stable
or Preview configurations are Preview, while Experimental, Internal and
Deprecated declarations remain unchanged. Real loader readback keeps
`reveg-mofe` and `reveg-10m-mofe` Experimental without changing either
scientific configuration.

Profile presents the policy text as `poweruser-2026-10-01` and submits only the
two required affirmative answers plus that version to the authenticated,
CSRF-protected `/profile/poweruser` endpoint. The server owns the account,
PowerUser role and `automatic-two-affirmative-answers-v1` decision rule. It
locks the current active account and commits the versioned acceptance,
automatic approval time and role association together. Repeats are idempotent,
unrelated roles remain, and an existing PowerUser receives no fabricated
historical acceptance. Self-service adds no internal group membership or
private Batch/Culvert access.

## Portland collection read admission (PCV-01)

[The combined viewer contract](../ui-docs/contracts/combined-watershed-viewer-contract.md) restores the existing PortlandGroup role's read admission for the explicit Portland collection catalog. It does not introduce a feature-action entitlement, migrate membership, grant mutations, or alter ordinary ownerless/public resource visibility. Its reviewed checkpoint and forest implementation are separate from FA-01/FA-02 milestones.

## PUUX-01 discovery and onboarding presentation amendment

Operator authorized execution 2026-10-13; implementation conformance pending.
The [PowerUser presentation contract](../ui-docs/contracts/poweruser-onboarding-contract.md)
owns Runs-page discovery, immediate-activation wording, post-grant Profile
refresh/destinations, legacy explanations, internal-statement disclosure and
consistent panel triggers. This replaces the manual-refresh-only completion
presentation; it does not change the two affirmative answers, statement text or
version, automatic decision rule, endpoint fields, atomic role/acceptance grant,
idempotence, internal memberships, CSRF or existing operational access.
Users without memberships retain voluntary internal acknowledgment through
secondary disclosure. Rationale: explain and complete access acquisition without
confusing it with separate internal permission or granting additional authority.

## Roads internal beta

Mariana requested restricted testing before management use. Roger authorized reclassification on 2026-12-01, including existing users. Roads actions on every project require current Roads beta group membership and the internal acknowledgment. Project ownership, prior use and technical roles grant no exception. Existing project checks and backend requirements still apply. Shared retained results follow ordinary project read permissions.

Review by 2027-06-30 (earlier on manuscript submission). Any extension requires a recorded decision. Changing the classification after review requires an explicit registry update. The beta does not postpone award deliverables.

## Palouse Agriculture and standalone WEPP-WQ

Standard Run WEPP on an existing project retains its ordinary run authorization, including simulations using configured hillslope chemistry. A Palouse grant governs preset creation and Agriculture scenario management, execution and cancellation. The standalone WEPP-WQ grant governs enabling the editor and editing its inputs. Revocation takes effect on the next protected action. Retained results follow existing project read permissions.
