# Correctness and user experience review

## Metadata

Reviewed 2026-12-24 UTC on `feature/gridmet-dewpoint` against
[CLIGEN-01, gridMET dew point](../../../schemas/cligen-executable-selection-contract.md#gridmet-dew-point),
[ADR-0192](../../../adrs/ADR-0192-gridmet-dewpoint.md) and the
[checkpoint matrix](20261224_contract_decision.md). Independent agents
contract_ui (QA) and contract_science (correctness) read the implementation
diff before commit. These reviews concern local code and test design.
The integrator checked the [execution evidence](verification.md).

Both reviewers verified the chain from master `5cadfcc7e` through
PR #887 `7f34ec0cc` and the standalone checkpoint
`e5f633626433dde17043996005a8acacb05595f9` (15:14:56 UTC).
The checkpoint follows both approvals at 15:14:18 and 15:14:22 UTC.
The implementation commit `245d6684b` follows the checkpoint.

## User outcome and valid states

The Jimf checkbox preserves existing behavior unless cleared. The next
eligible build uses that choice across the watershed and hillslopes.
New acquisitions keep the original derived values for both generators.

| Stored state | Action and evidence |
| --- | --- |
| Absent on old or new Jimf project | Read true without mutation. Explicit and implicit Jimf produce the same treatment. See `test_jimf_dewpoint_rebuild` and `test_dewpoint_preference_round_trip_and_stale_build`. |
| Saved true or false | Reload the actual include and rebuild. Test scaled CLI, revision, worker output and report. Omitted or forged ordinary build fields leave false intact. |
| Empty, null, wrong type | Preserve the page and unrelated controls. Mark the setting invalid. Block the dependent build until correction. See `test_bad_dewpoint_state_is_local_and_repairable` and `test_climate_dewpoint_control`. |
| Another dataset or generator | Hide on mode change. Omit on both Rust policies. Keep the choice for later and verify Rust PRN and mapped outputs with saved false. |
| Already acquired | Read without migration. Earlier flooring cannot be reversed by changing the setting. |
| Working, failed, accepted or archived | Inspect attempt status and bytes. Preserve published files on stale collection. Download the failed and active files and restore from the project archive. |

## User-reachable error policy

The dedicated JSON POST rejects invalid types and missing state with
400. The existing run decorator controls authorization and lifecycle
access. CSRF rejection, denied access and read-only state leave the NoDb
file byte-identical. The page restores the last confirmed choice and
reports an unsuccessful save. A pending save blocks an immediate eligible
build. CLIGEN-01 requires a stale build to stop at the publication boundary.
The existing centroid commit still precedes a separate revision.

## Generated artifact evidence and review checks

The [verification record](verification.md) traces synthetic weather from
both actual producers to the staged forcing, executable products, final
report, prepared WEPP inputs and model output. It distinguishes the raw
products from scaled and revised text. No dependency, queue topology,
authentication policy, deployment or generator release changed. Security
impact is low under the package assessment. This is a feature change.

## Findings and disposition

- QA approved the UI and run edit at 15:23 UTC. Added the requested real
  parser test for forged fields, Rust render and write checks, and the
  linked Climate Options help.
- Correctness flagged a medium gap in working and failed attempt evidence.
  Recorded the file inventory in CLIGEN-01, retained failed revisions,
  checked Browse, archive members and restoration, and compared revised
  hillslope dew point with the centroid. Post-fix review at 15:25:28 UTC
  cleared the finding and the additional coverage recommendations.

- 15:52:02 UTC. Correctness rechecked ancestry and the contention test
  correction at `0b1fece83` with no outstanding findings.

## Verdict and artifact observability

Approved for PR submission after the recorded gates. The observability
check used the normal Browse application and archive tasks on disposable
projects. It preserves the established project access boundary. No live
deployment or site-specific ET study was conducted.
