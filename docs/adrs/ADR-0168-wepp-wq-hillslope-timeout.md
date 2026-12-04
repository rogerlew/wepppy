# ADR-0168: Continuous WEPP-WQ hillslope timeout

Status: Accepted  
Date: 2026-12-04

## Context

On neutral-vapor, hillslope 33 exhausted four 120-second attempts with the beta 4 executable. Its progress output included simulation year 3. Each retry restarted the simulation.

## Decision and provenance

In the December 4 operator conversation (Pacific time), the operator requested a separate timeout for WEPP-WQ. Codex selected an initial 30-minute wall-clock budget per continuous hillslope attempt on projects with the module enabled. This replaces the ordinary 120-second single-OFE and 300-second multi-OFE limits on those projects.

## Rationale and consequences

The larger budget gives a progressing multi-year simulation time to finish. Module selection covers manual and management-driven projects and preserves ordinary budgets for other users of the same executable. Raising the global timeout would also delay detection of stuck ordinary runs. A stuck WQ hillslope can now consume roughly two hours over four attempts. The reported trace establishes the old limit was reached; it does not establish the completion time.

## Validation and rollback

Check the timeout passed to the worker with the module enabled and disabled. Compare future successful elapsed times and timeout summaries when revisiting the budget. Reverting the WQ-specific selection restores the prior limits.
