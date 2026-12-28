# ADR-0194: Use survey conductivity at the Forest-RS soil boundary

Status: Accepted for the opt-in Forest-RS producer
Date: 2026-12-28

## Context

The independent survey adapter inherited the Python V7778 writer's bedrock
proxy. Dividing by 1,000 after unit conversion can round a positive
conductivity to zero. That closed 31.3% of the modeled Blackwood area.

## Decision

For newly generated Forest-RS SSURGO profiles, convert the selected
restriction from micrometers per second to mm/h once. Where the survey
builder finds no restriction, use 0.10 mm/h. Keep explicit specialization
and run preparation overrides in their existing order.

## Decision Provenance

- Decision venue was the Blackwood operator session on 2026-12-28 at about 09:14 PST.
- The project operator and Codex participated.
- The operator chose the rule and confirmed the unmapped value.
- Codex implemented the change.

## Change Summary

| V7778 base conductivity (mm/h) | Prior and legacy | Forest-RS |
| --- | ---: | ---: |
| Mapped restriction with survey K in micrometers per second | K x 3.6 / 1,000 | K x 3.6 |
| No mapped restriction | 0.01 | 0.10 |

A mapped zero stays zero. Preserve the existing layer selection, active
flag, thickness, depth, retention, text precision and canned profiles.
Leave legacy SSURGO, uploaded files and existing projects unchanged.

## Rationale

The 2022 Blackwood archive used direct survey conversion at restrictive
contacts. The operator selected a separate effective value for missing
restrictions. It is an assumption about drainage below the modeled soil.
There is no site measurement establishing 0.10 mm/h.

## Alternatives Considered

Keeping the legacy proxy suppresses recharge at these contacts.
Dobre's unrestricted profiles used the deepest horizon (25.2 to 558 mm/h).
Extrapolating those conductivities through the bed would require further
physical evidence. A uniform 0.10 would discard observed contrasts.

## Consequences

Recharge, ET, water yield and timing can change. The D7a1 survey case used
0.01 where no restriction was mapped. Its results do not validate this
mixed rule. Review catchment water budgets before adopting it elsewhere.

## Evidence

- [Dobre et al. (2022), Blackwood model inputs](https://doi.org/10.4211/hs.12fce010911045f5b879730ad1f38388)
- [Forest-RS soil contract](../schemas/forest-rs-soil-producer-contract.md)
- [Producer verification](../work-packages/20261226_forest_rs_soils/tracker.md)

## Risk and Rollback Notes

Rebuild survey soils, treatments, stacks and prepared inputs together.
Re-preparing saved YAML preserves its existing base. If the rule or
export fails verification, restore the prior producer and regenerate
from the same source or restore the complete prior set of artifacts.

## Implementation Notes

The Python adapter owns this policy. The native selector continues to
return survey units. The Forest-RS resolver still owns specialization.
