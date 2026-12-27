# Security review of the Forest-RS soil producer

## Metadata

- [Package](../package.md) and [contract decision](20261226_contract_decision.md)
- Independent reviewer — Codex, nodb_contract, 2026-12-27 UTC
- WEPPpy `feat/forest-rs-soils` working changes over `8393c9b88`, Forest-RS `962f6446`, local PyO3 build from the [development evidence](evidence.md)
- Scope includes `wepppy/soils/forest_rs`, the NoDb producer and preparation callers, Disturbed rollback, Forest admission, `export-soil` and the Rust soil resolver. The [producer contract](../../../schemas/forest-rs-soil-producer-contract.md) governs these changes. Correctness and release qualification are separate reviews.

## Security triage decision

**High impact. Dedicated review required.** Editable project YAML enters a new subprocess and controls published physical inputs. The application installation, worker identity, admitted project root and deployment package are trusted. Project files, labels, saved configuration and prior outputs require validation. A local digest identifies changed bytes. It cannot establish who created the pair.

## Findings

| ID | Severity | Surface | Finding and evidence | Required action | Status |
| --- | --- | --- | --- | --- | --- |
| SEC-01 | Medium | No-prep admission | `forest._hill_controls` checked the conventional pair but accepted a control selecting a different soil. See the fixture check below. | The new check binds each inspected hill to its own export and preserves legacy routing. | Resolved |
| SEC-02 | High | File ownership | `profiles._publish` originally forced mode 0644, trusted the supplied directory and allowed linked inputs through raw reads or Disturbed backup. | The producer now validates roots, regular inputs and backup files before use. It respects umask and preserves existing modes. | Resolved |
| SEC-03 | Medium | Batch publication | A directory in place of the second destination left a newly published YAML after the export failed. Disturbed rollback does not wrap final preparation. | The writer now checks all destinations up front and restores prior files on replacement failure. | Resolved |

## Verdict

**Local implementation passed security recheck at 01:07:57 UTC on 27 December 2026. Hold release.** Zero open high, medium or low findings. Service identity and archive verification remain release requirements. No risks were accepted.

## Surface checks

| Surface | Assessment |
| --- | --- |
| 0. Valid states | The [decision matrix](20261226_contract_decision.md) covers absent, empty, populated, legacy, invalid and failed states. Omission keeps Python routing. Blank and unknown choices fail. Native single and multiple OFEs passed. See SEC-01 through SEC-03. |
| 1. Authorization and session | No new routes, user permissions, cookies, CSRF or session rules. Project access continues to rely on existing services. |
| 2. Secrets | The command line contains only the application binary, fixed command and stdin selector. No new credential requirement. The exporter inherits the worker environment and runs under the worker identity. |
| 3. Input and output | The safe YAML loader rejects duplicate keys. Rust uses typed documents and rejects unknown fields. The adapter checks ordered replies and inspects exported profiles. Pair digests detect stale inputs. |
| 4. Filesystem | Generated keys exclude path separators. Run siblings reject direct symlinks. Directory checks, file modes and replacement failure are covered by SEC-02 and SEC-03. |
| 5. Queue and subprocess | No queue graph changes. A fixed application path and argument vector select the exporter. No shell or project path in the batch protocol. Native tests use a private build. The worker still owns resource limits and cancellation. |
| 6. Agentic tooling | No production agent or MCP surface introduced. |
| 7. Network | No new network calls in the resolver or export path. Existing survey acquisition remains in WEPPpy. |
| 8. Supply chain | Cargo.lock records serde_yaml_ng 0.10.0. Extension API 1 and an exporter smoke test are required. Deployment must supply the trusted executable. Local checks do not qualify the deployed binary. |
| 9. Integrity and locking | Soils retains NoDb and Parquet ownership. Disturbed rollback tests cover YAML and maps. No new Redis lock protocol. Final preparation now restores prior siblings on replacement failure. |
| 10. Incident handling | Missing native dependencies fail explicitly. Export errors surface to the caller. Retain existing project diagnostics and use the original preset with its own data if disabling this investigation. |

## Validation evidence

Ran these tests with the private extension and exporter described in the [replay environment](evidence.md). No production binary was replaced.

```sh
python -B -m pytest -p no:cacheprovider -q tests/soils/test_forest_rs.py --disable-warnings
python -B -m pytest -p no:cacheprovider -q tests/nodb/mods/disturbed/test_modify_soils_mofe.py -k forest_soil --disable-warnings
```

Seven producer tests and two Disturbed tests passed. These include real export and reload, unknown selection, duplicate YAML, invalid keys, malformed later outputs, stale run siblings and rollback.

Two additional checks used temporary files, the Forest runner test's `project` fixture and the native producer test's `_task` and `_args` helpers. A fresh pair and `p1.run.toml` selecting `p1.sol` passed admission. Changing the fixture's soil binding to the existing `pw0.sol` also passed, despite the mismatch. Preparing a second destination where `p2.sol` was a directory raised `IsADirectoryError` and left `p2.soil.yaml` present. Neither check ran a production project.

### Recheck after corrections

Both test files passed together with the selection filter removed, 26 tests in total. The standard hill fixture still passed. The mismatched binding now raises `ValueError` and the directory conflict fails before either sibling changes. Real temporary directories confirmed rejection of symlinked raw and YAML sources, linked output directories and files, and linked files in a Disturbed snapshot. Under umask 077 newly published files had mode 0600. Replacing them under the original umask kept 0600. A separate test injected an `OSError` on the second replacement and used real filesystem operations for staging, the first replacement and recovery. Both original byte streams remained and the staging directory was removed.

## Artifact observability gate

The comparable module is existing generated Disturbed soil preparation. The contract places the source and prepared YAML beside the normal V7778 files under `soils/` and `wepp/runs/`. Local tests read the ordinary files, preserved previous outputs on validation failure and verified rollback. Canonical archive member coverage and byte-preserving restore, browser and download under the service identity, failed-job inspection and deployment-equivalent mounts and permissions still need evidence. No exception is approved.

## Residual risk and sign-off

No risk acceptance requested. The file checks assume the existing project writer lock and a trusted project root. The tests did not simulate a concurrent process changing links, a host crash or a second failure during rollback. Record service evidence in the [tracker](../tracker.md) before release.

- Security reviewer — Codex, nodb_contract, 2026-12-27 UTC
- Package owner acknowledgment, 27 December 2026 UTC. All three local fixes accepted. Keep the service-identity check open before any release.
