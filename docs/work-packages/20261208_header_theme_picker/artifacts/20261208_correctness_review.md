# Header theme picker correctness and visual review

The independent visual and interaction reviewers approved the implementation on `feat/header-theme-picker` against the [header contract](../../../schemas/user-notifications-contract.md#bell-and-listing) and [contract decision](20261208_contract_decision.md).

Chromium rendered the candidate Jinja templates, styles and scripts locally with representative signed-in and signed-out contexts. The 372 checks cover six widths (320, 390, 541, 768, 1024 and 1366 CSS pixels), two palettes and 16 header variants. In every case the picker was visible, rightmost and keyboard-named, with all 13 options. Each of the 180 rendered bell/icon pairs had identical color and a vertical center difference of zero CSS pixels.

| View | Evidence |
| --- | --- |
| Desktop, including legacy, dashboard, Help, run and report | [Light headers](screenshots/headers-1366-default.png) |
| Desktop shared shell, including account, utilities and Config Builder | [Light variants](screenshots/shared-1366-default.png) |
| Phone, including legacy, dashboard, Help, run and report | [Ayu Mirage headers](screenshots/headers-390-ayu-mirage.png) |
| Phone shared shell | [Ayu Mirage variants](screenshots/shared-390-ayu-mirage.png) |
| Full landing page viewport | [Desktop](screenshots/landing-context-1366.png) |
| Menus | [Native theme dropdown](screenshots/dropdown-open.png), [expanded landing navigation](screenshots/landing-menu-320.png), [report More at 320 px](screenshots/report-320-open-More.png) |
| Independent icon selection | [Three candidates next to the bell](screenshots/icon-candidates.png) |

The visual reviewers chose the vertical split. Final review verified that the visible icon opens the dropdown and that Escape returns to the control. Keyboard selection updated the page and persisted across reload and navigation. Default restored the original theme. All 13 themes passed the color check, including hover and focus. In system forced-colors mode, Chromium, Firefox and WebKit rendered both icons with the system link color.

The first pass found collisions in Config Builder, cramped Help fields and an unstable brand position with the mobile landing menu expanded. Responsive layout changes resolved these. An independent interaction review also identified clipped Mods and More menus after they moved to the left. The final review opened both menus where present in the run, report and legacy report layouts, passing 30 geometry checks.

An unknown saved theme reset to Default and cleared the invalid value. With browser storage blocked, selecting Ayu Mirage still updated the current page. Both cases passed axe on the shared picker. Browser checks used local template contexts; focused route tests covered Flask and Starlette rendering.
