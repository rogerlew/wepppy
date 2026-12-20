# Broad pytest wall time

**Completed 2026-12-20 22:13 UTC · Verified locally · WEPPpy test maintainers**

Ordinary broad pytest took **27m01s**, down from **66m18s** on the same host. The measured **59.2% reduction** exceeds both goals. All 14,671 executed tests passed. See [validation](artifacts/validation.md), [coverage review](artifacts/review.md) and [complete domain commands](../../../tests/README.md#broad-and-domain-validation).

## Objective and scope

Cut ordinary broad pytest elapsed time by **50%** with **55%** as a stretch goal. Keep comprehensive testing part of work on each affected domain. Measure collection and execution together on the same host and runtime. Exclude CI queuing and image setup. The latest remote baseline took 2,803.82 seconds. Use the corresponding local baseline for local comparisons.

## Selection decision

Preserve cheap checks and real examples of shared failure modes in unrelated work. Three fixed Roads and three Disturbed soil cases cover historically broken paths and distinct formats. The Disturbed grid repeats one loam across 55 labels resolving to 11 keys. Random grid samples miss the separate repeated-build regression. The Roads study repeats native execution across 516 profiles and requires complete outputs for analysis. Full studies stay available through targeted testing. Apply the same reasoning to repeated management, soil, postfire, deployment, timing, import, report and DEM work. Keep access control, archives, retention accounting and publication checks.

## Acceptance

Demonstrate ordinary and comprehensive collection, explicit path and filter behavior, independent native simulation selection, representative test execution and a timed passing broad suite. Record the measured change, recent first failures, residual risk and independent review. Preserve the scientific producers and existing coverage job. Document the affected-domain commands in tests/README.md and tests/AGENTS.md.

**Complexity budget** is the existing pytest plugin, its sharding and isolation callers, tests, guidance and evidence. No new dependencies, runners, services or production changes. **Security impact is low** because test selection can hide failures. Keep authorization and privacy tests and avoid a blanket slow marker exclusion. No dedicated security review required.

See the [tracker](tracker.md) and [execution plan](prompts/completed/implementation.md).
