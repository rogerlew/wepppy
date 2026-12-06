# Full feature access security review

Independent reviewer: security review agent. Baseline: `bb8d33dff`. Impact: high. The proposed account entitlement includes features registered after an administrator grants access. Security review required.

## Design and implementation checks

| Boundary | Required evidence |
| --- | --- |
| Grant authority | Active Admin authorizes the explicit, revocable membership for the intended account. Record the actor, target, reason, operation and future scope. Repeated initialization must respect revocation. |
| Feature entitlement | Both web and API use the shared evaluator. The target has a valid active group and the broad membership is active and unexpired. Explicit direct grants continue working independently. Ungated role/Dev/Admin functions retain ordinary authorization. |
| Resource and operation | Existing project authorization, readonly, supported operations, scoped tokens, backend and prerequisites still apply. Existing public-read and protected-read contracts remain in force. |
| Identity and acknowledgment | Resolve an active verified account on each protected action. Check current acknowledgment for membership-based action. Existing bearer tokens reflect the current database grant. Culvert and other service identities retain their established boundaries. |
| Deployment | Grant any approved account through an attributable transaction on the intended deployment. Production eligibility does not authorize account mutation during this review. Document deactivation, expiry and revocation behavior. |

## Findings and verdict

Baseline findings under review: existing membership mutations require a concrete feature-group match and record a fixed scope. The implementation needs an auditable representation of the grant's current and future reach. Validate disabled target and revoked umbrella independently from direct membership.

Implementation review and verification pending.

## Design disposition

Reviewed the [canonical contract](../../../schemas/feature-access-governance-contract.md#full-feature-access-for-a-provisioned-account) at `813985fde692fd222ea9006c39514c79a8061e70`. Design review passes. Registered, active grouped features gain an alternate membership source after the endpoint applies its ordinary resource policy. This covers protected workflow reads and gated operations. Ordinary reads keep their existing rules. Private Batch projects without owners already use Batch membership as their resource policy in Flask and rq-engine. An explicit different owner on a private, non-shared project continues to deny access. The audit contract explicitly covers future groups. Runtime conformance still requires implementation and regression evidence.

## Implementation review

The shared membership store queries account status, the target group's active state, the two possible grants and their expiry, and the account's current statement acceptance in one database statement. The alternate grant participates only in the human-account membership decision. Flask and rq-engine retain the verified-principal, project authorization and operation checks that lead to that decision. Service and MCP credentials representing an account still require their existing issuer binding and token scope. The registered Culvert integration keeps its specific feature grant. There is no change to the credentials or the token schema.

The migration creates the group definition. The registry reserves its key so future feature entries must select their own group. The existing mutation transaction verifies an active Admin, locks the target and group, and writes the actor, target, reason, operation and immutable current/future coverage marker. Scope rendering supports historical feature-specific audit rows and the new marker. A direct membership can still admit someone after a separate full grant expires. Deployments must provision the intended account independently.

The runtime diff introduces no service, outbound request, filesystem handler, worker, new HTTP route or secret. Existing session mutation CSRF and Admin boundaries apply to assignment and removal. Release evidence is limited to the revisions and tests named below. This review performed no live account or deployment mutations.

## Membership implementation verdict

Reviewed commit `42c3bbb0c0ca242d7db1e38b6188dd58d1a08d47` and the focused worktree validation results. The credential, registry, web, store and rq-engine test run passed 592 tests with six warnings. Worktree receipt `afc9e53171dc4430b1065d3800d7896c`. The signed-token OpenET route tests show removal denies the same token on its next action. The later-registration test verifies grant, acceptance/version, protected reads, resource denial, and revocation against real PostgreSQL. Tests separately cover expiry, inactive target and source, independent direct grants, registry key reservation, shared integration boundaries and audit rendering. This evidence covers application behavior. The execution tests bound scientific jobs.

**Security verdict for that revision:** pass. No open medium/high findings. This verdict covers account membership and its authenticated Admin workflow. The implementation lead retained the authenticated Admin workflow for deployment provisioning. Host ownership and the target account’s credentials do not establish an Admin actor. The non-null administrator audit identity remains mandatory for grant and removal.
