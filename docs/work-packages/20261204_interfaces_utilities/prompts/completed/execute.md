# Execute the Interfaces Utilities work package

Completed December 4, 2026. See the [tracker](../../tracker.md#forest-review-corrections) for the deployed result.

Work on `docs/interfaces-utilities`. The existing worktree at `/home/workdir/interfaces-utilities` is sparse. Run `git sparse-checkout disable` there before editing application code. Read the [implementation plan](implementation.md), [Utilities contract](../../../../ui-docs/contracts/interfaces-utilities.md) and [tracker](../../tracker.md), then execute the milestones end to end.

Implement all four public tools and the shared GeoParquet writer fixes, including explicit null for unknown CRS, attribute preservation and 3D round trips. Run scoped tests only. Exercise the actual mounted services, inspect the generated artifacts, verify clipboard behavior and iterate on desktop and phone screenshots. Update the plan and tracker with evidence, obtain independent correctness and security reviews of the implementation, and disposition their findings. Report any acceptance check that could not be verified.
