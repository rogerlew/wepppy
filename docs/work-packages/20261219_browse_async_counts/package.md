# Responsive Browse listings

Scope covers HTML directory navigation, directory scans in the shared
Browse service, slow diagnostics and regression coverage. Security impact is
high because a new read representation touches public filesystem handlers.
Dedicated correctness and security reviews are required. No deployment.

For Browse users and operators, success means navigable links before any
count finishes, progressive updates despite a blocked folder, no access
regressions and bounded shared work even for batch pages. See [tracker](tracker.md)
for the comparison against simpler approaches and review evidence.

Complexity budget covers one NDJSON representation of the existing GET,
a worker-local three-thread limit, browser fetch and existing proxy. No new
service, dependencies, storage, job queue or routing changes.

## Outcome

Local implementation and independent reviews completed 2026-12-19 UTC.
The [tracker](tracker.md) retains transport measurements, access and
cancellation corrections, validation limits and links to both reviews.
The decision is recorded in docs/schemas/browse-filesystem-contract.md
under Deferred directory counts. Production rollout remains separate.
