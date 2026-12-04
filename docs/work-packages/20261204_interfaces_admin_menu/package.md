# Interfaces Admin menu

Implement the [navigation contract](../../ui-docs/contracts/interfaces-admin-menu.md) in the Interfaces header, Profile, Flask routes, membership transaction and Run Sync API. The operator requested local implementation with scoped tests and screenshot verification. Security impact is high because the membership editor grants feature entitlements. Require independent security and correctness review. Reuse native disclosures, existing authorization boundaries and database transactions. No new dependency, service or schema is needed.

Acceptance requires rendered role matrices, authorized and rejected operations, scoped regression results and desktop and mobile captures of both menus. [Tracker](tracker.md)

Closed locally on December 4, 2026. The role-aware menus, Profile change and route guards passed scoped validation. [Screenshot evidence](artifacts/20261204_correctness_review.md) · [Security review](artifacts/20261204_security_review.md)
