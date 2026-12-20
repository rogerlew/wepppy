# Correctness and user experience review

## Metadata and outcome

The independent correctness reviewer approved the contract at 15:47:20 UTC on December 20, 2026. Base `e92b915daeee74d04c154b3dc0e3bc155b755e11`, checkpoint `5511e865802cf393e3a43d51bbf21dab2c643b7e`, first implementation `427a8e2bad2bfcc01db3cb37f258638925859cc6`. The final read-only review at 16:06:25 UTC covered that implementation and the remaining baseline guard committed in `44db2bd51ed550b83f5a7a504fd351e4ff9aff80`. The integrator ran the tests.

## Valid states and errors

| State | Expected outcome | Evidence |
| --- | --- | --- |
| New ordinary and Palouse projects | Offer verified 261221, keep aliases and working default logic | Binary policy, Builder and both Palouse tests |
| Saved 261220, missing pair or damaged notice | Keep the page and prior results available. Require explicit selection before execution. | Pure selector and warm discovery tests |
| Corrected selector with a previous baseline | Preserve existing Omni children and require a fresh baseline before reuse or reset | Omni route and direct service rejection |
| Completed publication, then changed selection | Keep the original citation through a valid archive restore | Run summary route, generation and archive tests |
| Missing, empty, redirected, unknown or inconsistent receipt | Suppress optional model metadata. Reject dependent runs on invalid current input. | Summary and runner negative cases, regular file checks |
| Default, traced, filtered and rerouted | Verify the admitted set, remove previous owned files and keep unrelated files | Connected fixture, catalog, README and threshold checks |
| Historic contrast | Preserve reads only while its bindings match. Require current inputs before execution. | Contrast freshness and invalidation tests |

## Findings and dispositions

At 16:00 UTC the reviewer identified two high priority problems. A retired choice could enter Fortran preparation and reset an Omni child, and the current release comparison hid previous contrasts. The execution check now precedes destructive work. Read-only comparisons separately accept the prior release and still verify input identities. The 16:02:56 recheck found the selector-upgrade case. The parent now needs a completed matching baseline before a batch can reuse results or a leaf can reset a child.

The medium citation finding was closed by requiring the applicable sediment files and comparing identities or digests. Contrast records copy the model tree independently so jsonpickle cannot replace a second record with a reference into the first. Restore compares raw entries. No open medium or high findings.

## Generated artifacts and observability

The real programs produced the interchange files, direct Parquet readers checked the rows and receipt hashes, and discovery read the generated catalog. Tests compare all physical table digests across tracing settings and verify the amount attributed in the annual file. A stale, missing or extra annual file prevents success. The run summary renders local trusted metadata and the interchange README contains a source checksum and rebuild path. Readback includes the generated ZIP and restored JSON. See the [validation record](20261220_validation.md).

## Verdict

Approved for the integration scope. Production identity, concurrent capacity and end-user browser downloads on a deployed service require separate qualification. Existing large route files grew slightly for the three report contexts. The shared partial and receipt reader keep the template and file checks in one place.
