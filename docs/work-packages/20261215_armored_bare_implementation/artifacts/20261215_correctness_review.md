# Correctness and user experience review of Armored Bare

## Metadata and user outcome

15 December 2026. AB-01. The operator wants low erosion and limited transpiration over exposed rock while retaining vegetation choices. Independent read-only reviewer pilot_contract reviewed the implementation, prepared inputs and evidence, and approved at 22:04:58 UTC. Codex recorded this disposition and executed the tests. This is a new feature.

## Valid states and error handling

| State | Expected result and evidence |
| --- | --- |
| Absent, legacy, hidden or off | No new defaults for current runs. Preserve the saved preference if omitted and reverse only prior automatic origins. Tested initialized and legacy state, route omission and on/off replay. |
| Empty or hostile | Reject null, blank, unknown tokens, nested values, conflicting fields or unauthorized attempts before enqueue. Reject invalid config or saved booleans. Covered by route and flag tests. |
| Populated and supported | The resolved continental-us profile, Disturbed, compatible gridded SSURGO supplier and land use allow detection. Only selected natural Bare with supported overlap can apply. The Blackwood case exercises actual authority and aligned rasters. |
| Unsupported or no evidence | Retain the preference. No match on missing soil, substitution, STATSGO, other supplier or component mismatch. Reject corrupt evidence, invalid grid alignment, missing targets and missing texture pairings. |
| Custom, edited or mixed | Forest, shrub, other classes, buffer segments and explicit overrides stay protected. Exercise a whole-unit Bare edit, same-key manual armor, a modified management, an unrelated map save and mixed segments. |
| Failed, conflicting or stale | Existing authorization, missing prerequisite, job conflict, upload and writer errors remain visible. A failed submission restores changes. A failed attempt retains the last successful result. Rebuild with current inputs. |

## Findings and resolution

The initial review found wrong area units, unbuilt Landuse access, buffer overwrite, lost MUKEYs on complete SSURGO failure and incomplete protection of user-managed files. Use cell area converted to hectares, guard inactive modes, skip final buffer elements, retain raw survey keys, compare source and target file identities and respect cover overrides. Normalize omitted and explicit default management directories so an unrelated map save remains valid. Skip generic RAP canopy replacement for Armored Bare. Cover builders without a completion event and clear an old enabled result even after a zero-match build. Refresh the status and checkbox from the report after land-use and soil builds.

The reviewer identified a reconstructed Bare control during development. The [retained replay](pilot_replay.csv) replaces it with freshly prepared clean Bare, Armored Bare and restored Bare files. Each comparison used the same survey profile and study forcing.

## Generated artifact evidence and observability

[Rebuild](rebuild.py) checked the selected key, effective assignment, detached NoDb values, both summary Parquets, the modified soil, prepared p547.sol, p547.man and pmetpara.txt. [Replay](replay.py) checked archive reference output, daily H.pass and H.wat and reversal. The [operator results](../package.md#prepared-inputs-and-reversal) identify the release, parameter differences and observable limits. Compare with ordinary Disturbed outputs under the [records contract](../../../ui-docs/contracts/armored-bare.md#project-records-and-recovery). Canonical archive and restore tests verified representative project paths and bytes. The private copy and browser harness used no production service.

## Verdict

Approved for the bounded pilot. No outstanding medium or high correctness findings. The [tracker](../tracker.md) distinguishes local model and browser checks from production acceptance. This evidence cannot establish field classification accuracy or qualify a deployed workflow.
