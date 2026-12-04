# Menu and authorization decision

Base revision d2c263c9700e1084e12ded0dca22ed4cc625b92b. On December 4 the operator approved the [five-route matrix](../../../ui-docs/contracts/interfaces-admin-menu.md), Admin-only membership changes, Profile shortcut removal and implementation with scoped tests and screenshot review. This changes policy and corrects older navigation predicates. Admin without Root gains Runid Query and membership administration and loses Run Sync. Root without Admin loses the administrative entry points. The two-role section gives operators a persistent reminder.

The navigation, feature access, Run Sync, endpoint inventory and WebSocket contracts accompany this decision. Feature action entitlements, run ownership, token scopes, CSRF and write atomicity retain their existing requirements. Scope includes the designated initializer and the existing legacy shortcuts for the affected routes.

Independent security review accepted the matrix and requested updating the initializer and API inventory. Independent correctness review accepted the matrix and requested correcting the inventory, legacy shortcut guards and an explicit screenshot check for both panels. Accepted all findings. Verify allowed and denied role combinations, real membership writes and audit readback, role-specific navigation and captured layout.

Supplementary review identified the receiver-side run_sync channel check and the RQ Info references in the catalog and RQ response contracts. Include those boundaries in implementation and validation.
