# Palouse Agriculture security review

**Triage** — High for the planned runtime work. Independent review is pending. Record reviewer, candidate commit, test identity, evidence and verdict here.

| Surface | Verification at implementation |
| --- | --- |
| Project creation and scenario submission | Exercise an eligible developer and a caller without entitlement through the existing UI and direct endpoints. Verify authorization before project or child creation. |
| WQ ownership | A management-owned project rejects manual save, removal and disabling on direct requests. Verify existing manual beta controls under their regular authorization. |
| Uploaded raster and catalog | Check run ownership, the allowed mapping, coverage and codes on the existing upload path. A failed upload or rebuild cannot publish a partially replaced footprint. |
| Generated files and workers | Inspect the paths actually consumed. Parent and children stage chemistry under their own run roots. Reruns retire only obsolete generated files belonging to that run. Exercise normal worker identity, request protections and scenario isolation. |

Log dated findings, severity, regression evidence and disposition. Close medium and high findings before implementation closeout. [Security review guidance](../../../prompt_templates/security_review_template.md)
