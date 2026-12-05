# Palouse tillage validation tracker

## Progress

- [x] 2026-12-05 UTC — Drafted the production-reuse contract, first matrix and work-package scaffold.
- [ ] Prove the real production sentinel, including management-owned chemistry, installed native kernel, consumed decks and interchange.
- [ ] Implement orchestration and negative cases. Qualify the full matrix and report.

## Decisions and dependencies

The owner settled the purpose and architecture. The proposed first scope is the current wheat/barley/fallow reference-N treatment family. Future rotations qualify after their catalog and tillage rules exist. Regional station and soil choices and the warm-up window are documented study-design choices for domain review. They can proceed as proposed when implementation is authorized.

At planning revision `b7a046c43` the preset selects beta 5, while the management-owned WQ input builder checks for beta 4. Verify the deployment candidate and resolve any confirmed discrepancy in production. Verify a paired native extension exposing the Palouse conductivity API. Also confirm the Gregorian HBP calendar capability and validated annual output path on that revision. These are technical dependencies for a qualifying run. Choosing a different coefficient, numerical performance threshold or release is outside this documentation pass.

2026-12-05 UTC — Completed three independent design reviews and [dispositioned all findings](artifacts/design-review.md). The first milestone will verify the beta pairing and produce the queued mulch-till witness before any matrix execution.
