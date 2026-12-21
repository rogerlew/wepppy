# Set Armored Bare surface conductivity

## Purpose and plan

Apply only the approved lookup change in the Disturbed data and management export. Use the ADR, contract and [decision record](../../artifacts/20261221_contract_decision.md). Review these first, check the parsed rows against the starting revision and document user adjustment. Revert only those cells to roll back.

## Progress

- [x] 2026-12-21 22:31 UTC. Prepared the amendment.
- [x] 2026-12-21 22:34 UTC. Confirmed the three tables and updated both help pages.

## Decision Log

Use 1 mm/h as an adjustable starting estimate in all four texture rows.

## Surprises & Discoveries

The catalog check assumes conductivity matches Bare.

## Outcomes & Retrospective

The Disturbed parser read 1 mm/h for all twelve entries. Only the Armored Bare conductivity cells changed. Superseded the old cross-class equality check for conductivity and retained the remaining checks. See the [tracker](../../tracker.md) for evidence.
