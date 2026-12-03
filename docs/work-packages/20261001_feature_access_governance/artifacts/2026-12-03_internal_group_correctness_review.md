# Internal group correctness and user experience review

The independent reviewer traced a Root administrator granting access, a member discovering the Palouse interface, and both applications applying the current decision after revocation. Review found an outdated role policy in the public catalog, editable controls during read-only access, missing authorization on scenario deletion, and incomplete group seeding in isolated browser fixtures. The implementation fixes each finding. The reviewer rechecked the worktree and reported no outstanding correctness or user experience blockers.

The rendered catalog test checks the access policy for every configuration and feature. PostgreSQL route tests exercise the grant, acknowledgment and revoke sequence for Palouse and standalone WEPP-WQ. The Interfaces and creation tests cover discovery and direct admission, including denial before allocation. The known preset also fails closed when its policy is missing.
