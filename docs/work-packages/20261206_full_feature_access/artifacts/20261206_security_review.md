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
