# Browse directory counts decision

Starting implementation 654815500b4d21a5c30a3289eb40cc30b7bbcbd6.
Operator approval on 2026-12-19 following the recommendation to decouple
counts and offload scans: “yeah. i think we have to go async”.

Intended presentation and transport change under the contract-first standard.
The exact amendment is in docs/schemas/browse-filesystem-contract.md,
Deferred directory counts. Its existing filesystem, name encoding, error
and access obligations apply together with docs/ui-docs/controller-contract.md
(page availability, presentation) and docs/schemas/weppcloud-csrf-contract.md
(read-only GET). No mutation, persistence, authentication or Files API change.
An additional same-page query is preferable to delaying all links or issuing
one request per row. Links and file sizes work even without scripts.

Validate a real directory page with no children, empty and large children,
ordinary and legacy files, NoDir roots, mixed states and punctuation. Exercise
sorting, filtering, pagination, stale names and delayed or failed counts.
Missing counts are expected and stay unavailable. Invalid optional responses
must leave navigation intact. Missing parents, denied credentials, traversal,
symlink escapes and private data retain the existing access/error policy.
Check the actual route and filesystem, concurrent responsiveness and browser DOM.
No generated artifacts or persisted optional settings are involved.

## Streaming revision approved 2026-12-19

After comparing one buffered response, per-folder requests, dynamic batches
and streaming, the operator approved the recommended one-request NDJSON
design with three concurrent scans per worker and cancellation on departure:
“that works. scaffold and execute contract first work-package to implement”.
This supersedes the buffered draft. Verify transport through a local proxy
with a real browser and an intentionally blocked folder, two overlapping
streams, disconnect, a changed target, fragmented data, a 100-folder batch
page, private descendants and symlink replacement. Use the existing read
guards, no client-provided child list. Files API clients still receive
their metadata in one response. No production action authorized.

At 18:52 UTC counts_contract_ux and counts_contract_security independently
approved the revised contract against 654815500, with no blockers. Accepted
the UX request to demonstrate early results and concurrent navigation
through a proxy. Security acceptance covers the streaming revision,
including disconnection and the previously recorded child-access cases.
