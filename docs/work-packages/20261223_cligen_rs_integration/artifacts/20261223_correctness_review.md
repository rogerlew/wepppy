# Correctness and user experience review

Independent configuration and runtime reviews of WEPPpy `cfa40f838` and
CLIGEN v6.0.0, 2026-12-24 04:37 UTC. Integrator synthesis. See
[contract deltas](20261223_contract_decision.md), [security](20261223_security_review.md)
and [process evidence](comparison.md). **Design only. Implementation sign-off pending.**

## User outcome and valid states

The author can reproduce a selection after reload. Normal Climate and
WEPP controls look familiar. Existing results remain readable when a
binary is retired. Give actionable errors at the dependent action only.

| Stored state | Expected behavior to prove |
| --- | --- |
| Never set, old named config, older flattened project, old NoDb, omitted Builder field | Preserve legacy execution, station and seed. No config backfill, missing optional component error or prompt. |
| Present empty, null-like, malformed, hostile path or unrecognized ID | No fallback. Keep run page and unrelated edits available. Block new affected creation or generation before mutation. |
| Explicit legacy or approved Rust | Round-trip exact ID without moving independent station/WEPP choices. Recheck executable before generation. |
| Valid flattened file, missing/bad manifest | Preserve existing warning-only read semantics. No authority invented from the manifest. Refuse operations already requiring a valid pair. |
| Missing or tampered release, stale registry, unsupported combination | Explain the blocked action without exposing host paths. Show retained results. Reject a stale Builder preview. Obtain a supported config or restore the approved installation. |
| Uploaded/downloaded data, old completed run, failed or superseded build | Preserve true source and historical results. Expose failure status without publishing incomplete bytes as current. |

Exercise independently with permitted and unauthorized callers, old and
current clients, query/body/token attempts, direct calls and queued replay,
all seed cases in [comparison](comparison.md), real station bytes, scaling,
mode transitions, retries and conflicting edits.

## Findings

- **C1 high, open.** Positive burn changes storm timing. Modified PRISM,
  E-OBS and AGDC use 12345 even on automatic. Verify the approved native stream, effective burn,
  disclosure and repeatability within each release. Never erase the distinction between
  `_cligen_seed_override` and generated `_cligen_seed`.
- **C2 high, open.** Preflight precedes router cleanup. A Rust failure
  before commit must preserve the previous working climate and metadata.
  After a staged centroid commit preserve its existing failure semantics. Exercise
  real timeout, nonzero exit, partial file, conflicting build and commit failure.
- **C3 medium, open.** Observed guards differ. Legacy can report
  `failed sn sd test` before the retry cap, even if it recovers. Rust
  `crates/cligen/src/rng.rs` reports exhaustion at 10,000. A successful exit,
  a quality score or `cap_give_ups` alone cannot establish equivalence.
  Qualify strict and silent-pass branches and their aggregate warning
  for PRN and mapped generation. Preserve the [timeout contract](../../../dev-notes/cligen-observed-runtime-contract.md).
- **C4 medium, open.** Confirm derived text, scaled selection, reports,
  citation and WEPP decks agree. A raw generator receipt cannot attest
  edited weather. Avoid stale sidecars and extra discoverable inputs.
- **C5 high, open.** Prove [mapped preparation](observed.md), masked
  calendars, trace storms, humidity and PRISM revision semantics. Exercise
  the route matrix and missing-input failures. A parent v2 cannot attest
  scaled or revised active text.
- **C6 medium, open.** Verify ordinary Builder visibility across identities.
  Preserve historical omissions through updates, forks and restore.
  Show effective dataset routes and seed behavior before creation.

## Generated artifacts and observability

Use retained Daymet attempts as precedent. Under normal project permissions,
keep a visible attempt directory with status, prepared inputs, YAML, log,
raw output, provenance and quality JSON, and useful failure evidence.
Publish only completed active files through the flat publication helper.
Do not let directory cleanup discard retained evidence. Verify paths,
status, hashes, semantic values and recovery through real writers.

| Evidence to retain | Current proof |
| --- | --- |
| Preview → saved config → reloaded NoDb → admitted job and worker | Static trace only |
| Prepared station/PRN → actual command → raw text | Two Linux fixtures only, outside WEPPpy orchestration |
| Mapped tables → text and v2, verified header and companions | [Released binary fixtures](mapped-probe.md) only |
| Matching companions → active climate → parsed monthlies, report lineage and CSV | Pending |
| Selected bytes → hillslope/channel inputs → fresh model results and visible reports | Pending |
| Failure inspection, denied access, archive member list and byte-identical restore, browser and download | Pending |

No implementation pass, deployment or incident repair claimed. Revisit all
open findings in an independent review of the actual implementation.
