# Header theme picker

## Purpose

People can open the theme list from the same small control at the right edge of each WEPPcloud masthead. The adjacent notification bell provides the scale and color reference.

## Progress

- [x] Inventory the headers and render three icon candidates in two palettes.
- [x] Commit the reviewed header contract.
- [x] Implement the shared control and review rendered desktop and mobile headers.

## Milestones and validation

Start from 4d3b40e03. Review the decision and commit the contract first. Update the shared Jinja picker, header composition and responsive CSS. Reuse the native select and existing theme runtime. Open the base, landing, help, run, report, dashboard, legacy, batch preview and query headers in Chromium. Capture screenshots with light and dark palettes and at desktop and phone widths. Check the bell, focus, ordering, selected option and persisted preference through reload. Run the focused template and frontend checks.

## Surprises & Discoveries

The query console uses the shared template loader but has its own masthead. The landing header currently hides shared tools when its mobile menu closes. Legacy report containers load Bootstrap independently.

## Decision Log

Two visual reviewers selected the vertical split circle from the generated candidates. Its upright silhouette matches the bell in both palettes.

## Outcomes & Retrospective

The shared picker is implemented. Browser screenshots and measurements cover all 16 header variants. See the package visual review for the verified layouts, menu interactions and accessibility checks.
