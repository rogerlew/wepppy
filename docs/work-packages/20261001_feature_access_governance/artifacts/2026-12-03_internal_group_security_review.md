# Internal group security review

**Impact** High. This change controls access to two Internal Beta workflows in Flask and rq-engine. The independent security reviewer inspected the registry, live account lookup, migration, creation, scenario admission and cancellation. The correction reuses the existing session, token, CSRF, live membership, acknowledgment and audit boundaries.

**Findings and disposition**

- A missing registry row could have allowed direct Palouse creation. The named preset now fails closed on missing or malformed group policy. Internal configuration IDs, packaged filenames and group keys must agree.
- Ordinary legacy creation overrides could enable WEPP-WQ. The legacy writer now sends users to the governed entry points before allocating a run. Ordinary module selections and unit overrides retain their existing behavior.
- The reviewer identified cancellation of admitted Agriculture scenario jobs as another protected action. Classification now checks the scenario task and the stored project input source for both parent and child jobs.
- Standard Run WEPP retains its documented project authorization for existing configured inputs. The WQ and governance contracts distinguish this from editing standalone WQ inputs or submitting Agriculture scenarios.

The reviewer rechecked all four dispositions and closed the review with no outstanding medium or high findings. The migration registers groups without assigning users. The existing audit store records group grants and removals.
