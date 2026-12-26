# More menu readiness decision

2026-12-23 21:35 UTC. Base `c896c3f5d4672ff32673786e8834cb5d7cbf364a`. The operator requested locking More until page readiness with a visible disabled state. This is a presentation change under [Controller Contract, More menu readiness](../../../ui-docs/controller-contract.md#more-menu-readiness), subject to Page availability, Singleton + bootstrap and Field identity and round trip in that contract. Implementation is pending.

The run header and both report shells expose the same Project actions. Native details can open before deferred JavaScript installs their handlers. On Forest, a trusted change at 5.041 seconds preceded bundle completion at 6.445 seconds. The marker remained and no POST occurred. PR 880 tracks accepted requests, so it cannot recover this click.

Show one disabled More control from initial HTML. Enable native disclosure only once Project has bound the handlers and initialized settings. A color change alone leaves keyboard activation possible. Waiting for external resources adds delay after actions already work. A missing or failed Project initialization must leave More unavailable and the rest of the page usable. Existing error reporting stays intact.

Scope covers the run header, the report header and their shared Project initialization. Preserve anonymous and authenticated visibility, declarative restrictions, individual disabled actions, normal menu dismissal, Mods and other headers. No permission, transport, queue, data, persistence or API changes. Security impact is low. Ship paired templates and rebuilt controller assets together. Verify initial markup, absent menus, delayed and failed scripts, keyboard, pointer, repeated initialization and a single real Readonly submission on Forest.

## Compatibility and state matrix

The following contracts keep their existing obligations.

- [GL Dashboard navigation](../../../ui-docs/contracts/gl-dashboard-navigation-contract.md) provides Browse and GL Dashboard in order for authorized anonymous and signed-in viewers.
- [Project TTL control](../../../ui-docs/contracts/project-ttl-control-contract.md) keeps the setting in both headers for all authorized signed-in users, including ordinary users.
- [Project-owned configuration](../../../schemas/project-owned-config-contract.md) preserves Config Summary where applicable. [Developer mode](../../../schemas/project-developer-mode-contract.md) retains all role and action restrictions.

Test ordinary and anonymous viewers independently from runtime state. A page without a run header needs no action. Absent, empty, populated or malformed optional settings must not delay the disclosure. Both report shells, including legacy _page_container, initialize through Project.getInstance without requiring a bootstrap call. A missing or failing Project leaves the disabled control in place. An unrelated controller failure must not prevent release. Verify the delayed state in both report shells, one exposed control at each stage, no focus movement during release and normal keyboard operation afterward.

## Independent reviews and disposition

- 2026-12-23 21:36 UTC. Correctness reviewer more_contract identified a medium documentation gap. Added the four compatibility references, runtime matrix and role coverage above. Reviewer confirmed resolution at 21:36 UTC. Clarified TTL access and kept the existing exact More selector unique.
- 2026-12-23 21:36 UTC. UX reviewer more_ux found no blockers. Accepted both low findings. Use a native disabled More… button with an accessible loading label during startup. Remove it when ready. Test focus and both report shells after Project initialization.
