# Correctness and visual review

The independent correctness reviewer checked the five-role matrix, legacy links, Profile removal and four Chromium captures. A full-app replay used a disposable PostgreSQL schema and Flask-Security session. The dual-role operator followed the Interfaces link, submitted a grant and removal through the form, and saw each recorded reason after refreshing the history. Profile rendered its personal access section and omitted the editor link. The browser server cleaned up the schema and test credentials after capture.

At widths of 320, 390, 768 and 1440 CSS pixels, keyboard activation opened the selected panel and closed its sibling. Tab reached its first link. Both panels were 200 pixels wide, sat four pixels below their triggers and aligned with the trigger’s right edge. Link boxes measured 174 by 40 pixels with 13 pixels from the outer panel edge. The label aligns with the link text. All panels fit within the viewport.

| Viewport | More open | Admin open |
| --- | --- | --- |
| Desktop, 1440 × 900 | [More](desktop-more.png) | [Admin](desktop-admin.png) |
| Mobile, 390 × 844 | [More](mobile-more.png) | [Admin](mobile-admin.png) |

The scoped Python run passed 200 tests. Route, template and PostgreSQL tests cover role combinations, direct access, CSRF, profile visibility and both membership operations. The installed preset image lacked the pinned Comrak module. The successful run used the existing development stack image in a one-off worktree container. [Test receipt](scoped-tests.json)

The reviewer also identified a Usermod consequence. Removing one’s own Admin role now removes access to Usermod. The checkpoint retained the existing self-removal policy. Extending that policy to Admin requires a separate operator decision.
