# Implement the Interfaces Admin menu

## Purpose and milestones

Operators discover their tools immediately after More. First ratify the five route guards and both dropdown groups in the navigation contract. Then implement the menu in interfaces.htm, update the Flask handlers, the transactional membership check and the Run Sync API and stream mint. Update existing shortcuts and operator guidance to match. Render each role state and exercise allowed and denied operations through focused route and persistence tests. Capture More and Admin in Chromium at desktop and narrow widths and inspect padding, alignment, clipping and keyboard order.

## Progress

- [x] Record operator approval and two independent contract reviews.
- [x] Implement the routes, navigation and scoped tests.
- [x] Verify browser artifacts and complete independent implementation reviews.

## Surprises & Discoveries

The deployment initializer uses the same membership transaction as the web editor. Include that actor in the role change.

## Decision Log

Require Admin at the web and database membership boundaries. Require both roles for Run Sync including status and stream access. Keep existing token, session and CSRF requirements. Use native disclosure grouping to avoid overlapping panels.

## Outcomes & Retrospective

Completed locally on December 4. The isolated wctl run passed all 200 selected tests. The Go streamauth package passed. Full-app browser evidence confirms the UI and audited membership workflow. Four retained screenshots and the two independent reviews are in the artifacts directory. Revert the task commits together to restore the former navigation and authorization.
