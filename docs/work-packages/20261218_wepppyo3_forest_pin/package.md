# Adopt the WEPPpyo3 Forest reader

WEPPpy reporting and operations need one Linux CPython 3.12 package that can scan original WEPP Forest Parquet and read daily HBP 2.2 results. The old startup check correctly refused the replacement binary. Updating the build revision in isolation would prevent service startup.

## Scope and acceptance

The complexity budget is one existing dependency update, its digest assertion and documentation. No new dependencies, services, privileges or runtime switches. Require both built images to select the verified package, valid command handoff, old and misplaced package rejection, and real catalog and daily reporting readback. Keep weighted HBP 2.2 composition forbidden. The [review](artifacts/20261218_correctness_review.md) records the checks and the [tracker](tracker.md) records the handoff.

Security impact is low. The existing native reader processes additional valid report encodings. The publication workflow changes one dependency revision with no changes to build destinations, credentials, triggers, permissions or deployment wiring. The origin, API and single-digest checks stay in force. A dedicated security review is optional. The protected workflow still requires external authorization of each exact policy transition before integration or publication.

Forest qualification, executable selection, RQ, NoDb and deployment remain separate. This work changes no simulation or routing defaults.

## Locally validated on 2026-12-19 UTC

Both candidate images passed the [startup and consumer checks](artifacts/20261218_correctness_review.md). The [commands](artifacts/reproduce.md) and [completed plan](prompts/completed/implementation.md) preserve the local evidence. Proceed to separate Forest release qualification with the original report bytes. Retain the matched rollback pair and coordinate the development bind before any future rollout.
