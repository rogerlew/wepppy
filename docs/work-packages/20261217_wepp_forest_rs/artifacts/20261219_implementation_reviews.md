# December 19 implementation reviews

Two independent read-only agents reviewed the working changes against the contract checkpoint at 03:12 UTC. Both examined implementation commits through eaff2b14c again at 03:25–03:26 UTC with the three connected replays and the first two isolated no-prep trees. Both recommended holding release. The later corrective work at 292feb043 and its subsequent worker probes have separate evidence. Neither review approved release or deployment.

## Correctness review

| Severity | Finding | Disposition |
| --- | --- | --- |
| High | Forced conversion moves the existing directory and can discard the backup before validation | Removed displacement and deletion in CLI, service and RQ. A second review identified a partial-directory retry blocker. 292feb043 runs conversion on temporary copies and renames validated output into an empty target. Existing nonempty targets still need separate operator recovery. |
| High | Copied or unavailable IDs could bypass selection validation and reach cleanup | Blocked candidate discovery and positional launch. The recheck found omitted or unchanged invalid legacy IDs. 292feb043 checks live choices before queue-side mutation and again in four worker entry points. Ordinary saved projects remain readable. |
| High | Generation, HBP and routed files could change without detection | Verify the exact source inventory, read full HBP calendars, compare PASS dates and peaks, rehash routed products and bind queue metadata, attempt, Topaz mapping and input identities. Failed loss-grid replay stayed incomplete. Prepared-project locking and retry qualification remain open. |
| Medium | False completion on loss alone, stale phosphorus, late timestamp and hillslope-only failure | Native results need a recorded join. Block stale phosphorus and verify before the timestamp. Withhold hillslope-only execution. Existing legacy loss fallback still lacks attempt tracking. |
| Medium | Published roles rejected by pass inference and Builder, full SWAT path still reachable | Separated trusted metadata lookup from positional launch. NoDb parse, reload and HBP inference exercised on test inventory. Reject native SWAT and weighted AgFields projects. Real Builder and effective mode admission remain open. |
| Medium | Incomplete output comparison and protocol coverage | Require the entire expected inventory, exact byte comparisons, bounded JSONL, terminal accounting and standalone finalize/verify records. Hard interruption, recovery and production multi-worker tests remain open. |

## Security review

| Severity | Finding | Disposition |
| --- | --- | --- |
| High | Automatic exposure, stale choices, cleanup and migration could damage existing projects | Closed discovery, tightened dispatch and admission and preserved occupied targets. The follow-up identified the same legacy ID and interrupted-conversion gaps as correctness. Applied the changes above. |
| High | Untrusted state could omit files, substitute symlinks or replay another attempt | Reject missing or extra files and linked receipts, check generation and source digests, propagate compact admission metadata and verify worker input and mapping identities. Prepared input admission and race testing across workers remain incomplete. |
| Medium | Bootstrap admission order, nested destinations, unbounded frame and pre-limit hashing | Moved the no-prep input check ahead of payload application, restricted input and output paths, bounded progress and checked TOML size before hashing. A production checkout, changed-link races and full archive/restore remain unqualified. |

The follow-up confirmed the raster exclusion, HBP decoding, no-prep binding, routed verification, forced backup preservation and closed discovery. Test-only inventory substitution, one worker, synthetic geometry and disabled optional exports limit all four queued replays. Keep R1 retirement and public selection on hold.

## Final review of 292feb043

At 03:36 UTC both reviewers confirmed the six repeat trees and continued the hold. Correctness confirmed the saved ID, pass inference, timestamp ordering and interrupted-target fixes. Security found that missing aliases still passed the inventory check and that partial migration products could be published. Correctness flagged the staging path and risk of missing chemistry and catalog refresh. Security also flagged the saved-ID correction path in Bootstrap and the timing of finalization.

Subsequent changes check executable files and modes for both roles including aliases, use the effective submission ID, perform Bootstrap autocommit before marking completion, stage a sibling runs directory, check hill input groups and required products and refresh the real catalog after publication. Distinguish the retained inventory from repeat job IDs. These changes require live service qualification before release. Linked or external chemistry sources, interrupted catalog refresh, alias replacement races and late notification failure remain unqualified.

The last changes landed in e8518bf5b. The [post-review regression and live migration checks](20261219_qualification.md#verification-after-the-last-review) passed. The hold remains in effect.

## Forest development follow-up

The operator requested development availability, deployment and live testing. Independent correctness and security reviews examined the working inventory and the live evidence. At 635ec968a the reviewers confirmed the proposed-executable checks, pre-cleanup validation, submission binding, effective options, Bootstrap correction, and native Palouse management and calendar reads. AgFields checks apply to the incompatible execution and routing paths.

Both identified stale event and rank tables after a changed watershed rerun. Security also found an interrupted retirement could lose native markers before the legacy success signal. Both reviewers confirmed the fixes in eeb6f9f05. The interruption regression, real Bootstrap rerun, preserved summary and changed routing comparison are in the [Forest deployment record](20261219_forest_development.md).
