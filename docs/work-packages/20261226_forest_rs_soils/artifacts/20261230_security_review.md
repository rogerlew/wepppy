# Disturbed OSS security review

30 December 2026 UTC · High review tier · Local application only

[Contract](../../../schemas/disturbed-oss.md) · [Checkpoint](20261230_contract_decision.md)

The qualification application mounts the existing authenticated Builder
router alone. No upload endpoint accepts a catalog, a path or a binary.
The service operator controls the pinned executable inventory and the
frozen native catalog. The generator is a fixture and Forest is a candidate.
Neither may be installed from this work package. Keep the application,
its data, and project roots isolated from shared services.

The first independent security review found two medium issues in the
changes since 3964fe399. Restoring a manifest with altered recipe or binary
fields could pass worker admission. Linked directory roots could bypass
the leaf checks. Use one revision across preview, config and manifest.
Compare pins before admitting work and again before publishing. Reject
linked current, plan, model and report roots and open the publication
lock without following links. The read-only recheck at 14:49:13 UTC
cleared both findings for the isolated boundary.

The regression suite must swap a role sidecar, submit a stale revision,
alter saved pins without touching config.cfg, redirect links, restore
archived artifacts and check that an ordinary selection remains usable.
An unsuccessful attempt must leave its predecessor accessible. The
trusted working directory assumption still applies. Private preparation
is not safe for concurrent editing by untrusted users.

The test harness substitutes claims, user association and TTL and uses
disposable roots. It does not certify the deployment, live authorization,
authenticated Browse or downloads. Before exposing any recipe in a shared
service, require approved release metadata, ordinary route access controls,
source and region coverage, explicit retention review and live verification.

## Disposition

The second independent implementation review on 30 December at 14:49 UTC
also cleared the revised scope. It flagged the reliance on seeded provider
state in the fixture. The final test takes the selected catalog and mode
from the initialized Climate controller before staging offline data. The
two gridMET copies exercised the rejection and restore checks above.
Accept for the isolated test application only. Keep the operator inventory
and mounted directories outside user control.
