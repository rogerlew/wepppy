# Theme swatch correctness and visual review

The visual and interaction reviewers approved the menu against the [header contract](../../../schemas/user-notifications-contract.md#bell-and-listing). Chromium rendered the branch templates in representative local signed-in and signed-out contexts. The open menu passed 186 checks across 16 header variants at 320, 390 and 1366 CSS pixels. All options were reachable, including the final Cursor theme in a constrained viewport.

| Desktop, light | Phone, dark |
| --- | --- |
| [Open menu](screenshots/landing-1366-default-user.png) | [Open menu](screenshots/landing-390-ayu-mirage-user.png) |
| [Desktop headers](screenshots/contact-1366.png) | [Phone headers](screenshots/contact-390.png) |

Each preview uses the underlying theme variables. Independent pixel samples for 52 swatch pairs agreed with the expected page color and primary color composited over that page within one RGB level. The generated theme bundle retains all previous token values. An independent check exercised the [final option at 320 px](screenshots/bottom-ayu-mirage-320.png) and [system forced colors](screenshots/forced-colors.png). Rows retain readable names and selection checkmarks.

Chromium, Firefox and WebKit passed opening, typeahead, arrow navigation, selection, Escape, Tab, Shift+Tab, pointer dismissal, a second click or tap, persisted reload and restoring Default. Review caught a typeahead reset issue and a focus transfer that could reopen the list. Both received cross-browser retests. A scoped axe scan passed for the enhanced menu and the plain native select used on browsers without popover support.
