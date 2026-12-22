# TRACE-01 contract decision

Base 2713b1080e6b2ccfbefa6786553bc4dd1c385ba3. December 22, 2026 UTC. Operator accepted the proposed on/off and zero-default kg controls, conditional on advertised support, with concise purpose and cost guidance. Requested scaffolding and execution. This additive WEPP enhancement closes no unrelated owner work.

## Scope and compatibility

- docs/ui-docs/contracts/wepp-exec-version-selection-contract.md covers live selection in run_0, wepp_pure and wepp.js. No binary probe or change to allowed choices.
- docs/schemas/request-payload-contract.md and wepp-run-input-contract.md cover typed fields through ordinary and Bootstrap parsing, existing WeppInputParser and wepp.nodb. Reject bad scalar types, null, blank, duplicates, overflow and unsupported activation before mutation. Save with existing locks. Absent legacy fields need no migration.
- docs/schemas/forest-native-contract.md and ADR-0187 cover forest.py preparation. Omit both keys when off. Inspect actual enabled, filtered and disabled watershed TOML and output metadata, and check no-prep and independent rerouting. Preserve hillslope inputs.

Unchanged authorities include docs/ui-docs/controller-contract.md and docs/schemas/{wepp-executable-selection,nodb-persistence-concurrency,rq-response,weppcloud-csrf,project-owned-config}-contract.md. Scope excludes execution policy, physical defaults, runner publication changes, job wiring and other controls. Security impact is low. Preserve server-side capability checks independent of presentation. Exercise missing, malformed, inactive and populated states on the real include, selection changes, disabled fields, correction and saved reload.

## Independent reviews and disposition

At 14:00 UTC on 2026-12-22 trace_contract and trace_security independently approved the contract read-only with no high or medium findings. Accepted both low clarifications. Reject repeated form fields and retain normal JSON duplicate-key semantics. Omit both keys on checkout and SWAT actions. Reject explicit overrides on both no-prep endpoints, keeping dormant state unrelated to checkout execution. Exercise raw JSON singleton arrays, explicit false and zero, stale selection and switch-back. No open findings.
