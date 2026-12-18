# Explain read-only storage during forks

On December 18, job 5c29ddf1-c498-4fbd-aab9-e9182f1839e5 failed before
copying. Opening the source catalog lock returned EROFS on wepp3. Even a
constant diagnostic failed with the production Discord token bound to
/dev/null. The project has since moved to /wc1. The original trace is lost.

For project owners and operators, report the affected directory and next
action, preserve failure semantics and restore safe diagnostics for disabled
Discord notifications. Security impact is high because secret handling and
public failure messages change. Require independent security and correctness
reviews. See [decision](artifacts/20261218_contract_decision.md) and
[tracker](tracker.md). Exit requires direct readback of the UI, job error
and sanitized diagnostics. No queue, mount, permission or rollout changes.

Local scope completed December 18, 2026. The tracker records the unrelated
broad-suite failure and separate production rollout boundary.
