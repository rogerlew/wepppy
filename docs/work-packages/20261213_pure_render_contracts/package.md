# Pure control render test organization

**Started 2026-12-13 23:16 UTC** · In progress

## Scope and objectives

WEPPcloud contributors have to search 5,334 lines to find the setup and checks for a single control. Group the cases in `tests/weppcloud/routes/test_pure_controls_render.py` by the templates they exercise. Keep the existing pytest path, individual selectors, fixture imports, marker and HTML checks usable by CI and developers.

## Complexity budget and review

Use ordinary Python modules, pytest and the existing Jinja fixtures. Keep test setup local to this suite. Exclude changes to application code, templates, dependencies, global collection hooks and infrastructure. Security impact is **none**. No production behavior, generated artifact workflow or parameterization changes require a separate review or ADR.

## Success criteria

Run the original path before and after the extraction. Compare every pytest identifier, decorator and assertion, exercise the three fixture consumers, measure source and function sizes with the repository analyzer and run the broad gate. Record any environment limitations separately.

[Tracker](tracker.md) · [ExecPlan](prompts/active/implementation.md) · [Earlier fixture isolation](../20261121_pure_controls_render_refactor/package.md)
