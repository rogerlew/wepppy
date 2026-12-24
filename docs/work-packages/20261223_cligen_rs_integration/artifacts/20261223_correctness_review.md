# Correctness and user experience review

Independent configuration and runtime reviews of WEPPpy `cfa40f838` and
CLIGEN v6.0.0, 2026-12-24 04:37 UTC. Integrator synthesis. See
[contract deltas](20261223_contract_decision.md), [security](20261223_security_review.md)
and [process evidence](comparison.md). **Implementation review follows the original findings.**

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

- **C1 high, addressed.** Positive burn changes storm timing. Modified PRISM,
  E-OBS and AGDC use 12345 even on automatic. Verify the approved native stream, effective burn,
  disclosure and repeatability within each release. Never erase the distinction between
  `_cligen_seed_override` and generated `_cligen_seed`.
- **C2 high, addressed.** Preflight precedes router cleanup. A Rust failure
  before commit must preserve the previous working climate and metadata.
  After a staged centroid commit preserve its existing failure semantics. Exercise
  real timeout, nonzero exit, partial file, conflicting build and commit failure.
- **C3 medium, addressed.** Observed guards differ. Legacy can report
  `failed sn sd test` before the retry cap, even if it recovers. Rust
  `crates/cligen/src/rng.rs` reports exhaustion at 10,000. A successful exit,
  a quality score or `cap_give_ups` alone cannot establish equivalence.
  Qualify strict and silent-pass branches and their aggregate warning
  for PRN and mapped generation. Preserve the [timeout contract](../../../dev-notes/cligen-observed-runtime-contract.md).
- **C4 medium, addressed.** Confirm derived text, scaled selection, reports,
  citation and WEPP decks agree. A raw generator receipt cannot attest
  edited weather. Avoid stale sidecars and extra discoverable inputs.
- **C5 high, addressed.** Prove [mapped preparation](observed.md), masked
  calendars, trace storms, humidity and PRISM revision semantics. Exercise
  the route matrix and missing-input failures. A parent v2 cannot attest
  scaled or revised active text.
- **C6 medium, addressed.** Verify ordinary Builder visibility across identities.
  Preserve historical omissions through updates, forks and restore.
  Show effective dataset routes and seed behavior before creation.

## Generated artifacts and observability

Use retained Daymet attempts as precedent. Under normal project permissions,
keep a visible attempt directory with status, prepared inputs, YAML, log,
raw output, provenance and quality JSON, and useful failure evidence.
Publish only completed active files through the flat publication helper.
Do not let directory cleanup discard retained evidence. Verify paths,
status, hashes, semantic values and recovery through real writers.

## Implementation review

Independent runtime and configuration reviewers rechecked the corrected
implementation. The integrator owns the following dispositions. The
[verification matrix](verification.md) separates project and producer proof.

| Finding | Resolution |
| --- | --- |
| C1 | Native burns and the automatic modified-station burn of 12345 are explicit in help and the evidence record. A repeated maximum-burn run matched. See the [downstream comparison](comparison.md#wepp-readback). |
| C2 | Moved mode, size, installation and projection checks ahead of cleanup. Rust leaves unmanaged parent climates intact and bypasses legacy detachment for managed projections. Removed an intermediate automatic seed dump. Checked corruption, failed acquisition, real timeout and stale admission. Staged centroid commits keep their established scope. |
| C3 | Injected exhaustion after a successful native process for both policies. Strict failure preserved prior bytes. An authorized bypass persisted a warning. An independent native quality rejection remains a hard failure. |
| C4 | Revised hillslopes use the published donor instead of a placeholder. Raw directories are excluded from fallback report discovery. Verified scalar scaling, active hashes, lineage, copies into both decks and fresh hillslope output. |
| C5 | Checked mapped source order, calendar boundaries, wind joins, adjusted station bytes and eligible counts, dew point and trace rounding, paired metadata, source preservation and point and spatial cases. A malformed header cannot pass the handoff. |
| C6 | [Chromium](browser.md) exercised creation without extra permissions and stale inventory recovery. Config reader, writer, update, fork, clone, batch and restore tests cover preservation and denial paths. |

No medium or high local implementation finding remains. Shared storage,
production authorization, real upstream acquisition and full watershed
reports remain deployment evidence. No live rollout was performed.
