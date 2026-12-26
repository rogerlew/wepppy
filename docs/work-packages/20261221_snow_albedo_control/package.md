# Constant snow albedo

[Plan](prompts/completed/implementation.md) · [Decision](artifacts/20261221_contract_decision.md) · [Tracker](tracker.md)

Implement the operator-requested fixed fraction from WEPP advanced options to Forest run controls. Leave deployed releases and the historical default intact.

Security triage is high impact because existing public request handlers consume a new scalar. No changes to permissions, identities or trust roots. The independent security review is recorded in the decision. Recheck actual implementation at closeout.

## Local verification

- Rust a64d620e passed 616 workspace tests. The 14,245-day Mica Creek replay matched the parent daily water table byte for byte with omitted and explicit 0.50. At 0.70 mean SWE rose 3.73 mm.
- 589 focused WEPPpy tests passed in an isolated checkout. Another 70 admission tests ran with disposable Redis in the local virtual environment. [Security review](artifacts/20261221_security_review.md) records the corrections. Usersum links passed.
- A temporary connection test supplied the candidate's capability response to the WEPPpy writer. The candidate executed the generated hillslope and watershed controls at 0.70 and produced 22 Parquet files. This bypassed release selection for the experiment only. The installed 261222 release remains unchanged and requires 0.50.
- Broad preflight was unavailable due to a Node lock mismatch, missing native parser provenance and missing Comrak in the image. Focused runs used the pinned Comrak wheel in scratch.
