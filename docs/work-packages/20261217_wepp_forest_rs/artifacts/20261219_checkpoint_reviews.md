# Independent contract reviews

Reviewed 2026-12-19 02:59 UTC against 7a977c0ba and the proposed amendments including ADR-0183. Read-only agent reviews, separate from implementation acceptance.

| Reviewer | Finding | Disposition before checkpoint |
| --- | --- | --- |
| contract_correctness and contract_security | Medium, CSV path bases | Corrected explicit and implicit WQ destinations in Inputs and execution. Test approved links, changes and collisions. |
| contract_security | Medium, provenance trust and archive scope | Require protected run state outside Bootstrap and output. Inventory actual paths. Reject rewritten sources plus receipt and stale jobs on retry. |
| contract_correctness | Medium, admission completeness | Specified exact fresh daily or hourly pass set, all eight tables, conditional WQ, groundwater state and empty subsets. |
| contract_correctness | Medium, Fortran WQ flags and deadlines | Scoped both to Fortran and recorded the two actual native capabilities in the WQ contract. |
| contract_correctness | Low, contradictory migration advice | Replaced destructive guidance in the interchange README. |

Both accepted subject to those corrections. All accepted and addressed in the contract. Security remains high for implementation. The reviewers require actual admission, recovery and worker evidence before release.
