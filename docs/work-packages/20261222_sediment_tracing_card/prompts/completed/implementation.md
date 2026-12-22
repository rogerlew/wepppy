# Select annual hillslope sediment tracing

## Purpose and context

A WEPPcloud user can ask Forest to label hillslope sediment as it moves through channels and report annual delivery at the outlet. The executable and output checks already exist. Expose only their existing controls.

## Progress

- [x] 2026-12-22 UTC. Locate the installed role capabilities and benchmark evidence.
- [x] Review and commit the contracts.
- [x] Implement, verify and close.

## Surprises & Discoveries

The 261221 engine could trace but its sidecars did not declare support. The installed 261222 release declares both controls. The performance comparison includes the daily writer alongside tracing.

## Decision Log

2026-12-22 UTC. Keep off and zero defaults. Bind visibility to the selected supported executable. Keep checked-out inputs authoritative. No extra hillslope regeneration.

## Plan of work and validation

From the WEPPpy root review the contracts listed in artifacts/20261222_contract_decision.md with two independent readers. Commit the disposition before editing code. Exercise the real WEPP include and controller under wepppy/weppcloud, validate request fields in wepppy/microservices/rq_engine/wepp_run_payload.py and persist on Wepp under its existing lock. Inspect the actual pw0.run.toml produced by wepppy/nodb/core/forest.py and the annual Parquet metadata after native execution. Test default, cutoff, disable, legacy, unsupported and malformed cases. Use wctl run-pytest on the affected tests and run the controller Jest suite from wepppy/weppcloud/static-src. Keep runs in disposable directories. Roll back by reverting the implementation, leaving prior settings ignored and historical outputs readable.

## Outcomes & Retrospective

Implemented locally in ef6a2ce53 after the 4e61f4de2 checkpoint. On 2026-12-22 UTC the native reroute reproduced identical physical output hashes and changed only the annual attribution as requested. The tracker records focused validation and the broad preflight limitation. The card reuses the standard collapsible card and numeric field alongside WEPP Exec.
