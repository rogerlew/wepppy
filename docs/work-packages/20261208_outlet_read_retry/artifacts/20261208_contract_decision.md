# Outlet read after worker completion

Base revision 0ff9a23c0fb2e4047e61a975ccc87c2b2e654208. The operator requested a wait and retry when the outlet query reads None after job 7fd36e6c-aa78-4e54-b727-77263990130f. The run exception log places the failed serialization 72 ms after completion. The paired report dereferences the same optional value in its template.

The controller contract section “Report pages and optional Outlet controls” records the response decision. The NoDb persistence/concurrency contract governs fresh reads. Preserve populated and legacy outlet payloads, authorization and report verification. Wait only for an absent outlet, with two detached rereads after 100 ms and 200 ms. Return empty display results on exhaustion. Malformed state and read errors retain normal exception handling. Validate immediate, delayed and persistently absent responses and propagation of genuine read failures. Implementation pending.

Two independent read-only reviews approved the checkpoint on 2026-12-08 before implementation. The compatibility reviewer confirmed both empty responses match existing map consumers. The correctness reviewer requested a real watershed snapshot replacement during the wait and distinct coverage for persistence errors. Accepted both.
