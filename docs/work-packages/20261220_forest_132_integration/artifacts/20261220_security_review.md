# Security review of Forest 1.3.2

## Metadata and triage

High impact. This change replaces trusted executables, admits prepared TOML and renders provenance from restored projects. The independent security reviewer approved the contract on December 20, 2026 at 15:47:32 UTC against `e92b915da`. The [decision](20261220_contract_decision.md) was committed in `5511e8658` before implementation. The reviewer inspected the candidate independently and read-only. The integrator owns the [test evidence](20261220_validation.md).

## Findings and verdict

At 15:59:44 UTC a medium finding covered citations surviving changed or missing sediment files. A low finding covered malformed contrast releases appearing historical. Both were closed by the 16:03:06 UTC recheck. Require matching daily and conditional annual inventories with identity and digest fallback. Require a regular contrast receipt and reject a mixed old release and current model. Approved, with no outstanding security findings. The subsequent correctness guard requires a matching baseline before Omni reuse.

## Surface checks

| Surface | Review outcome |
| --- | --- |
| Valid states and page availability | Unavailable choices remain correctable. Optional citations fail closed without disabling unrelated reports. |
| Auth and sessions | Existing run authorization and output scope still apply. Public Help uses release links only. |
| Secrets | No credential, signing key or account lookup added. |
| Inputs and rendering | Typed tracing settings and nonnegative finite cutoffs. Only trusted release metadata supplies links. A hostile project URL fails the equality check. |
| Paths | Fixed filenames, regular-file checks, bounded optional receipt reads and previous publication verification before deletion. |
| RQ and processes | Existing leases, admission and worker checks. Same command structure, pass memory and queue graph. Retired choices fail before reset. |
| Agent tooling | No new remote tool or agent interface. |
| Network | Citation and source downloads are direct public links. No request-time network dependency. |
| Supply chain | Verified Linux archive, two executable roles, ELF checks, pinned sidecars, original notes and shared source notice. Warm-cache tampering disables discovery. |
| Integrity and concurrency | Prior receipts govern retirement. Current controls govern output acceptance. Source bindings and existing job ownership still govern publication. |
| Logging and recovery | Existing failure diagnostics remain. Restore the previous code and complete binary inventory together. Preserve failed outputs for inspection. |

## Artifact observability and residual risk

Replacement and restore cases check the actual daily and annual files, catalog and displayed provenance. Receipt comparisons detect inconsistent records. They do not independently authenticate an entire hostile project that has been coherently replaced. No new signature scheme or remote trust provider. Keep live service qualification and legal and award review with the operator.
