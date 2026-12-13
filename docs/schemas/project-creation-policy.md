# Project Creation Access Policy

## Status and Scope

Implemented as of `43be30d31` and validated in the development Compose stack on 2026-09-07. Production enablement remains operator-controlled. The anonymous-creation policy governs `POST /rq-engine/create/` (including `/rq-engine/api/create/`) and `/interfaces/` only. This document also describes the signed-in legacy configuration catalog. Fork, archive restore, builder, batch, and test-only creation retain their existing authorization contracts. This is not a site-wide prohibition on anonymous run allocation.

## Configuration

`WEPPCLOUD_ALLOW_ANONYMOUS_PROJECT_CREATION` defaults to true when absent. After trimming whitespace and case-folding, `1`, `true`, `yes`, `on` enable anonymous creation; `0`, `false`, `no`, `off` disable it. Empty and other explicit values are configuration errors, never a permissive default. Flask fails configuration loading with ValueError; rq-engine returns canonical HTTP 503 with code `creation_policy_configuration_error` before processing creation. Both consume the same parser. Compose must preserve an explicitly empty value for validation and supply true only for an unset variable. Changing the value requires applying configuration to both services.

## API Authorization

With true, preserve existing authentication precedence and CAPTCHA behavior. With false, explicit rq_token and Authorization credentials retain precedence, signature/scope/revocation validation, and existing errors. Expired rq_token may recover through the existing same-origin authenticated cookie path. Without explicit credentials, resolve the authenticated cookie even if cap_token is supplied. A missing/invalid cookie or origin denial yields canonical HTTP 403 with code `anonymous_creation_disabled` and message `Sign in to create a project.` Existing exceptional auth errors retain their errors; no permissive fallback is allowed.

A CAPTCHA alone cannot authorize creation with false. Deny anonymous requests before CAPTCHA verification, idempotency reservation, run directory allocation, metadata mutation, or jobs. Payload parsing and missing-config validation may precede authorization and retain existing 400 errors.

Validated user tokens and browser identities continue through existing active-user/ownership resolution. Validated service and mcp tokens with existing creation scopes retain their current behavior. Session tokens authorize existing-run access, not new top-level creation: reject all session tokens in restricted mode, even those carrying user_id. Clients must use a user token or authenticated browser cookie without explicit session-token credentials. Unknown token classes are denied. Valid-but-disallowed token classes use the same HTTP 403, `anonymous_creation_disabled`, `Sign in to create a project.` envelope; invalid credential validation errors retain precedence. Existing default-mode session-token behavior remains unchanged. Inactive/deleted/conflicting user identities retain existing run_ownership_failed errors and create no artifacts.

## Interfaces

Internal interfaces use the group's current action decision for both the card and direct project creation. Palouse Agriculture has one presentation exception: its card description and guide are public, and each launch control uses the preset’s current action decision. Palouse requires the Palouse Agriculture group and the Internal acknowledgment. Missing Palouse policy fails closed before project allocation. Legacy creation overrides cannot enable WEPP-WQ or select its input source. Choose the registered preset for management-driven chemistry or enable the standalone editor through Mods. [Feature access governance](feature-access-governance-contract.md)

For anonymous visitors with false, server-rendered `/interfaces/` omits creation forms/buttons, creation context-menu actions, CAPTCHA prompts, and creation-only CAPTCHA scripts. It remains readable and includes a sign-in link. Logged-in visitors retain role-authorized launch actions without CAPTCHA. True retains current UI behavior. Information and feature maturity visibility remain governed by the feature registry; this access policy is an additional launch gate, never a grant of role permission. Stale pages cannot bypass API enforcement.

The two I-CREWS presets validate their inherited named-preset override
allowlists before allocation through both the flattened writer and legacy
creation paths. Use the canonical IDs for I-CREWS creation. Unsupported
overrides and alternate selectors for these presets return HTTP 400 with
`project_config_validation_failed`. See the
[I-CREWS interface contract](../ui-docs/contracts/i-crews-interface-contract.md).

Project reference overlay sources and selection are preset-owned. Overlay validation applies to durable and legacy creation before run allocation. [Configured reference overlays](../ui-docs/contracts/configured-map-overlays.md#config-and-project-snapshot)

## Compatibility and Rationale

Default true preserves existing deployments. False changes only the named creation surface; CAPTCHA for login, registration, fork, and run/report viewing is independent. Both UI and API gates are required because hiding controls alone cannot prevent direct HTTP creation. Preserving service/mcp access supports existing non-browser operators; rejecting run-scoped session tokens prevents a scope-bearing token from bypassing the human-account policy. No run schemas, model parameters, or queue dependencies change.

## Error and Safety Contracts

Errors follow [RQ response contract](rq-response-contract.md). Cookie authorization follows [CSRF contract](weppcloud-csrf-contract.md); the policy must not weaken origin, session, or CSRF checks. Creation permission is independent of existing run-access permissions.

Named-preset initialization failures also follow [creation initialization diagnostics](rq-response-contract.md#named-preset-creation-initialization-diagnostics): explain recognized causes and next actions safely, and preserve searchable log correlation. Implemented and validated in development on 2026-09-09.

Every failed response from either named-preset create alias also follows
[creation failure coverage](rq-response-contract.md#named-preset-creation-failure-coverage),
including validation/authentication errors and otherwise unhandled exceptions.

## Legacy configuration catalog

The separate login-required `/create/` page is for advanced users. Recommend
Config Builder for new projects and link to it above the catalog. Explain that
most listed configurations are obsolete and that existing projects still
reference them. Offer one default create action per listed configuration.
