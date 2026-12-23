# More menu correctness and user experience

2026-12-23 21:40 UTC. Independent reviewer more_contract approved the diff against checkpoint `65c342991` on `fix/more-menu-readiness`. No blocking or medium findings. [Decision and scope](20261223_contract_decision.md) · [More menu readiness](../../../ui-docs/controller-contract.md#more-menu-readiness)

## User outcome and failure class

A native disclosure could open while deferred JavaScript was downloading. Two trusted unchecks in Chromium at 6 Mbps and 100 ms latency on Forest sent no request. The disabled button now occupies the disclosure’s place until the shared Project initialization completes. Only one More control is visible. No focus transfer or stored click occurs.

| Loading | Ready |
| --- | --- |
| ![More shown disabled with an ellipsis beside Mods](pending.png) | ![More with dropdown arrow beside Mods](ready.png) |

## State and interaction coverage

- Both header templates and the legacy report container rendered for signed-in and anonymous viewers. The Pure report already renders Readonly and Public to anonymous viewers. That difference from the run header remains, with mutation authorization enforced by the server. The TTL control stays limited to authenticated viewers.
- Chromium used the actual rendered Pure and legacy report shells and rebuilt bundle with delayed delivery. Both viewer types retained focus, then opened More with Enter, Space and pointer. Escape and outside clicks dismissed it. A failed bundle download left More disabled with unrelated navigation still available.
- Existing Project tests exercise absent headers, optional and malformed TTL data, and disabled actions. The new test failed before release logic existed. Repeated singleton access leaves an open menu open. No optional setting, map, worker, or other controller is required for release.
- On Forest, the test browser alone received the candidate Jinja-rendered More markup and controller bundle. During delayed load the button was disabled, the disclosure was hidden and early interaction sent nothing. After release, one check and one uncheck submitted one POST each. Jobs `ef894a82-a950-4e8a-9886-124094babcf5` and `315565d2-694a-491d-bc30-3b5c57b21fec` finished. READONLY and manifest.db appeared together and then disappeared. Reload matched both states. Cleanup job `62f519ae-51dc-4fdf-910e-579d781c6bb3` finished.

## Limits

This is browser and implementation evidence. No production access, deployment, or manual screen reader pass. Publish paired templates and controller assets together. A missing controller leaves More disabled. Existing browser diagnostics and unrelated page content remain available.
