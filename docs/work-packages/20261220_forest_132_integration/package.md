# Integrate WEPP-Forest 1.3.2

Started 2026-12-20 15:43 UTC. [Tracker](tracker.md) · [ExecPlan](prompts/active/implementation.md) · [Controls](compliance-matrix.md)

Replace the 261220 development pair with the published Linux 261221 pair. Scientists should be able to cite the exact release that produced a result and retrieve its source without relying on the current installation or contacting a service when opening a page.

WEPPpy owns selection, execution, receipts, output validation, archives, reports, downloads and documentation. The Rust project owns the release and science. The PI and university own award reporting and legal conclusions. Security impact is high because this changes trusted execution and consumes restored records. Require dedicated security and correctness reviews.

Use the existing runner, receipt files, project archive, catalog and templates. No new dependency, service, queue, privilege or deployment topology. Keep the 6 GiB pass budget, aliases, unqualified combinations and unrelated defaults. Exclude production rollout, tracing controls, maps and new scientific calculations. Do not rewrite saved projects.

Acceptance requires paired trust checks, readback of native artifacts, safe historical reads, visible citation and source access, operator documentation, recovery evidence and focused and broad test results. Report unverified deployment boundaries separately.
