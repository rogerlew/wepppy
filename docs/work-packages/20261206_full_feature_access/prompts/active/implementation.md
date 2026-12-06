# Implement and verify full feature access

## Progress

- [x] Record the cross-deployment account grant and revocation semantics in the [feature access contract](../../../../schemas/feature-access-governance-contract.md#full-feature-access-for-a-provisioned-account).
- [x] Implement audited grant administration and shared evaluation. Exercise current and newly introduced groups with an existing token. Revoke the grant and repeat the request.
- [x] Complete independent security review and focused application regression tests. All 592 tests passed with zero skips. The broader suite runs separately. [Security review](../../artifacts/20261206_security_review.md)
- [ ] Verify the named account on each supported deployment and record the rollout result.

## Surprises and discoveries

Forest's dev-agent held nine specific memberships after an actual rq-engine run token was denied Palouse access. Its current statement acknowledgment and those memberships were verified independently.

## Decision log

The maintainer selected a single grant for current and future groups. The existing store can check entitlement after token verification, allowing immediate revocation and eliminating token reissue on a registry addition.

## Outcomes and retrospective

Record the exercised paths, release identity and verified deployment states here at handoff.

The production account database had no dev-agent identity at preflight. Identity provisioning and feature approval are separate operations. The feature grant uses an authenticated administrator and preserves attribution in the existing immutable event history.

The owner scheduled the production dev-agent grant for the next planned wepp.cloud release. After the normal integrated deployment applies the migration, a signed-in production grant administrator adds permanent Full feature access to the existing verified account 5750 and checks effective access with a token issued before the grant. Record the release SHA and the attributed grant event.
