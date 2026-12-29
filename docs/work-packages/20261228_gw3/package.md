# GW3 recharge consumer

[GW7 prepared-project migration, reporting and rollback](gw7.md) now exercise this reader with the staged pair. The original GW3 findings below describe the consumer-only milestone.

**2026-12-28 22:30 UTC · Local reader qualification complete**

[Verification](tracker.md) · [Plan](prompts/completed/implementation.md) · [Implementation](../../../wepp_runner/forest_recharge.py)

Forest-RS GW2 at `6dcb3050` reserves HBP 3.0 for bottom drainage in m³.
Older passes supply withdrawals. Changing a filename cannot convert between
these quantities. Keep the existing production runner, release checks,
NoDb and reporting generation intact. This module has no production caller.

## Consumer contract

The eventual WEPPpy producer must verify the binary pair and sidecars,
then call `preflight` with both capability responses, both sidecar declarations
and the installed extension before starting any hill. A missing role or
schema stops the run. The isolated positive test uses synthetic writer and
router declarations and the actual candidate extension. The released
roles cannot select this path.

The launch owner supplies `HillInputs.resolve` with first year, year count,
writer and all resolved hill inputs keyed by native ID and role. Stage only
passes from that launch. `publish` reads each pass once, validates the
embedded identity and calendar, retains those bytes, writes a typed
Parquet projection and binds their digests in `H.recharge.json`. A single
pointer replacement publishes the set after every hill succeeds. Call
`current` with the expected launch to validate a generation before reuse.
The cache identity excludes routing parameters so a change to the aquifer
alone can reuse the hill passes. Keep immutable directories until readers
finish. Production retention and orchestration belong to GW7.

## Scope and risk

The Forest-RS and WEPPpy maintainers share the GW2 manifest and the GW3
acceptance harness. Exit requires matching readback, rejection of missing
support and isolation of unsuccessful generations. Security impact is low.
Only trusted fixture inputs and a private destination are used. No routes,
permissions, user controls, installed binaries or deployment changes.
A separate security review is unnecessary for this isolated check.
