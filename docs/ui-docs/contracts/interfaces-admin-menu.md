# Interfaces Admin menu

Implemented and verified locally on December 4, 2026.

## Menu behavior

On `/interfaces/`, show an **Admin** dropdown immediately to the right of **More** for signed-in users who hold the explicit `Admin` role. Place it immediately after More in reading and keyboard order, including when the header wraps. Use the existing More menu’s native disclosure, focus treatment and link styling.

Move **RQ Info**, **Run Sync**, **Usermod** and **Runid Query** out of More. Add **Feature Access**. Render the eligible links once, in the order below, using Flask endpoints to respect the site mount. Each destination enforces the same role requirement on direct requests.

| Menu order | GET path relative to the site mount | Required roles for the link and route | Previous route guard |
| --- | --- | --- | --- |
| RQ Info | `/rq/info-details` | Admin | Admin or Root |
| Runid Query | `/dev/runid_query` | Admin | Admin and Root |
| Feature Access | `/admin/feature-access` | Admin | Root |
| Run Sync | `/rq/run-sync` | Admin and Root | Admin |
| Usermod | `/usermod` | Admin and Root | Root |

For users holding both roles, insert a visual divider after Feature Access. Immediately below it, show a small, non-interactive label reading **Admin + Root** above Run Sync and Usermod. Keep the label visible whenever the dropdown is open, including at narrow widths, and use it as the accessible name for that group of links. Render the divider, label and both links together only for dual-role users.

Remove **Manage feature groups and decision history** from Profile for every role. Admin users reach the membership editor through **Interfaces → Admin → Feature Access**. Profile continues to show the signed-in user’s own feature-group status and acknowledgment controls. [Profile internal access section](../../../wepppy/weppcloud/templates/user/_internal_access.html)

## Role audit and compatibility

Admin membership suffices for the first three links even when the account also holds other roles. Root alone grants access to none of the five destinations. The old More menu offered Runid Query to Dev, Admin or Root individually, although the handler required both Admin and Root. Align menu visibility and direct route access with the required roles in the table. [Interfaces header](../../../wepppy/weppcloud/templates/interfaces.htm) · [Administrative routes](../../../wepppy/weppcloud/routes/admin.py) · [RQ Info](../../../wepppy/weppcloud/routes/rq/info_details/routes.py) · [Run Sync](../../../wepppy/weppcloud/routes/run_sync_dashboard/run_sync_dashboard.py)

Apply the dual-role requirement to Usermod submissions and to the Run Sync workflow, including enqueue, status and Run Sync stream access. Enforce the role checks before changing roles, issuing dashboard credentials or enqueueing work. [Usermod handler](../../../wepppy/weppcloud/routes/admin.py) · [Run Sync API](../../../wepppy/microservices/rq_engine/run_sync_routes.py) · [Run Sync stream authorization](../../../wepppy/microservices/rq_engine/stream_routes.py)

Usermod allows operators to remove their own Admin role and prevents removal of their own Root role. An operator who removes their own Admin role loses access to Usermod. The operator chose to retain this existing self-removal policy.

Any active Admin can open Feature Access and add or remove feature-group members, including an Admin who also holds Root. The membership POST and the database write must each enforce Admin membership. A Root-only account cannot perform either operation. Show the User management shortcut on that page only to viewers who can open Usermod. [Feature access governance](../../schemas/feature-access-governance-contract.md)

## Other destinations considered

- Keep **Create Batch Run** in More for this change. Its current menu predicate checks Admin, but its route checks the `batch_runner` feature group for the create action. Aligning that existing shortcut with group membership is a separate correction. [Batch Runner authorization](../../../wepppy/weppcloud/routes/batch_runner/batch_runner_bp.py)
- Keep **Config Builder** in More, where PowerUser and Dev also discover it. [Interfaces header](../../../wepppy/weppcloud/templates/interfaces.htm)
- The Runs user picker already consumes `/runs/users`, an Admin-or-Root JSON endpoint. The access log requires a specific run and configuration. Both fit their existing workflows. [Runs routes](../../../wepppy/weppcloud/routes/user.py) · [Access log](../../../wepppy/weppcloud/routes/admin.py)

## Acceptance checks

- Render the Interfaces header for Admin alone and Admin with Dev. Verify exactly three links in order and the absence of the divider and group label.
- Render it for Admin with Root. Verify the first three links, divider, visible Admin + Root label and two grouped links in order. Verify the label stays visible while the menu is open and keyboard focus moves through links in reading order.
- Verify that anonymous, ordinary signed-in, PowerUser-only, Dev-only and Root-only viewers receive HTML without the Admin disclosure. Check that More omits all four moved links for every viewer.
- Render Profile for ordinary, Admin-only, Root-only and dual-role accounts. Verify that Profile contains no link to the Feature Access administration page and still renders the personal access section according to the user’s state.
- Exercise all five GET routes directly with Admin-only, Root-only, dual-role and ordinary accounts. Compare admission to the table and verify anonymous requests are denied. Exercise Usermod submissions and Run Sync operations with both single-role cases and the dual-role case.
- Exercise both membership operations through the form and by direct POST. Verify that Admin-only and dual-role accounts can add and remove members with an audited reason. Verify that a Root-only account receives 403 on an otherwise valid POST and that neither membership nor audit history changes.
- Capture More and Admin open separately at desktop and narrow widths. Verify adjacent triggers, consistent link padding and aligned text, with both panels fully inside the viewport.
- Verify the remaining More entries against their existing visibility rules. Check keyboard operation at desktop and narrow widths and resolve links under the configured site mount.
