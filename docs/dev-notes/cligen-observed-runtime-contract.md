# CLIGEN Observed Runtime Contract

This note captures the WEPPpy caller contract for CLIGEN observed input mode
(`-O <prn> -t6 -I2`).

## Process Contract

`Cligen.run_observed` runs CLIGEN with:

- per-attempt timeout: `20` seconds
- timeout retries: `3`
- retry backoff: exponential base `0.5` seconds, capped at `5.0` seconds, with
  jitter

Timeouts are treated as flake candidates only while retries remain. A timeout
attempt is terminated, any partial `.cli` is removed, and the next attempt starts
from a clean output path. If all attempts time out, `run_observed` raises
`TimeoutError`.

If CLIGEN exits non-zero, `run_observed` removes any partial `.cli` and raises
`RuntimeError`. A non-empty `.cli` is accepted only after CLIGEN exits with
status `0`.

## Rationale

The `intriguing-kingmaker:p980` incident showed that a short observed CLIGEN
timeout can leave a non-empty but truncated `.cli`. The run ended at
`22 May 1981` because WEPPpy killed CLIGEN after 5 seconds and then accepted the
partial output. The wrapper must not treat non-empty output as success after a
timeout or non-zero exit.

CLIGEN itself is responsible for returning a clean status at the end of valid
observed input. WEPPpy is responsible for process supervision and for ensuring
partial products from killed or failed attempts cannot be mistaken for valid
climate files.

## CLIGEN-01

[Project selection](../schemas/cligen-executable-selection-contract.md)
extends supervision to Rust PRN and mapped attempts. Isolate retries, retain failed attempts outside active
files, and require matching companions before acceptance. Honor caller
overrides including strict EDDE with 120 seconds and no retries. Rust reports
exhaustion. Use it for strict failure or authorized aggregate warnings.
Do not infer earlier recovered Fortran warnings from Rust exit status.

### Runtime evidence

The project-owned `[climate]` settings can be written by a typed preset
or [Config Builder](../ui-docs/cligen-generator.md). A mapped example is

```ini
[climate]
cligen_binary = "cligen-rs-6.0.0"
cligen_observed_input = "parquet"
```

Use the normal snapshot machinery to create a new flattened project.
Do not edit existing config pairs. Queue metadata binds the effective
selection, parsed seed, mode and spatial mode for a pinned job. Rebuild
from current state when a worker reports stale admission.

Inspect `climate/cligen-build-*/build-status.json` and the individual
`series-*/status.json` records. Each retry runs `cligen run inp.yaml` in
its own directory. Inputs and outputs use fixed local names. A series
may complete before the enclosing build fails. A process interrupted
without unwinding may leave a working receipt. Treat it as incomplete.
A completed raw series alone cannot establish the active weather.
The report checks the current watershed text against `cligen-active.json`
and the corresponding completed build receipt. If attribution is damaged
or the weather changes, the report omits the attribution.

For station serialization, normalize CRLF to LF. Replace non-ASCII bytes
only in the UTF-8 display name in columns 1–41 of record one. Keep the
byte positions of all fields, the original station and both identities.
Invalid numeric records fail without repair. See the
[station audit](../work-packages/20261223_cligen_rs_integration/artifacts/verification.md#station-catalogs).

Rust requires a project-owned directory or managed projection before
generation. If a project shares a parent climate through an unmanaged
link, retain that climate or materialize an independent project before
regeneration. Never write through a link to the parent. A failure before
publication preserves accepted files. A failure after an existing staged
centroid commit can leave the accepted centroid without revised hillslopes.
Repeat the build after correcting the cause. The publication helper
rolls back ordinary exceptions during commit. It cannot atomically replace
a group of files across a machine crash.
