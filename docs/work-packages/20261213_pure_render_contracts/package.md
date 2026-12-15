# Pure control render test organization

**Started 2026-12-13 23:16 UTC** · **Closed locally 2026-12-13 23:26 UTC**

## Scope and objectives

WEPPcloud contributors have to search 5,334 lines to find the setup and checks for a single control. Group the cases in `tests/weppcloud/routes/test_pure_controls_render.py` by the templates they exercise. Keep the existing pytest path, individual selectors, fixture imports, marker and HTML checks usable by CI and developers.

## Complexity budget and review

Use ordinary Python modules, pytest and the existing Jinja fixtures. Keep test setup local to this suite. Exclude changes to application code, templates, dependencies, global collection hooks and infrastructure. Security impact is **none**. No production behavior, generated artifact workflow or parameterization changes require a separate review or ADR.

## Success criteria

Run the original path before and after the extraction. Compare every pytest identifier, decorator and assertion, exercise the three fixture consumers, measure source and function sizes with the repository analyzer and run the broad gate. Record any environment limitations separately.

[Tracker](tracker.md) · [ExecPlan](prompts/completed/implementation.md) · [Earlier fixture isolation](../20261121_pure_controls_render_refactor/package.md)

## Local outcome

The 205-line entry point collects all 316 cases from ten template families. It preserves the existing selectors and fixture imports. The extraction retained all assertions from the corrected Palouse reference. All 91 related checks passed, including eleven repeated render cases.

The full suite stopped on an independently reproduced PRISM native binding error. Repository-wide validation remains incomplete. See [validation evidence](tracker.md#validation-evidence) for results and runtime details. Remote integration and deployment are outside this package.
