# Constant snow albedo

[Plan](prompts/active/implementation.md) · [Decision](artifacts/20261221_contract_decision.md) · [Tracker](tracker.md)

Implement the operator-requested fixed fraction from WEPP advanced options to Forest run controls. Leave deployed releases and the historical default intact.

Security triage is high impact because existing public request handlers consume a new scalar. No changes to permissions, identities or trust roots. The independent security review is recorded in the decision. Recheck actual implementation at closeout.
