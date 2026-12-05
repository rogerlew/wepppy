# Forest overlay qualification

Validated 2026-12-05 UTC on the Forest development stack. The implementation branch is `feat/configured-map-overlays`. Browser evidence uses the actual run page and GL dashboard from the bind-mounted deployment checkout. The first candidate commit is `0c7f57673` and the activation and defensive rendering revision is `406af2158`.

## Creation and persistence

The isolated backend gate passed 157 tests covering Ron, the project creation route and dashboard template. Both writer modes passed the Palouse group/acknowledgment tests. Malformed definitions and reserved request fields fail before allocation. A real Ron survived disk reload after a preset edit, while a later run picked up the new label. Empty snapshots pass explicitly through the creation route. The two module stubtests and repository test stub check passed.

## Browser observations

The development test-support API created fresh disposable projects because the smoke account lacks the Palouse launch entitlement. Normal creation authorization was exercised separately in the route suite. The browser made ordinary authenticated requests to the actual project pages. The smoke test removes only the fixture it creates. The public CAF service provided live PNGs near Pullman on both pages. Selecting the checkbox exposed all ten classes and the USDA credit. The host qualification compared the persisted Ron overlay array and both page contexts. [Single-source snapshot](palouse-overlays.json)

The second fixture added one source to an otherwise identical config. Chromium rendered an opaque magenta test image over live CAF tiles. The test sampled the screenshot and required over 1,000 magenta pixels after enabling the first overlay last. Both toggles and legends retained their order across real basemap switches. Requests at camera zoom 16 used native zoom 15. A 503 and then a redirect raised a source-specific status while the other overlay stayed visible. The redirect destination received zero requests. Disabled CAF imagery made zero requests. Successful requests carried neither credentials nor referring page information. Reopening each page restored the configured visibility. [Two-source snapshot](two-overlays.json)

| Map | CAF imagery | Two active overlays |
| --- | --- | --- |
| Run page | [Run map crop](run-caf.png) | [Upper test layer](run-stack.png) |
| GL dashboard | [Dashboard crop](dashboard-caf.png) | [Upper test layer](dashboard-stack.png) |

The browser test lives in `wepppy/weppcloud/static-src/tests/smoke/reference-overlays.spec.js`. Run the opt-in smoke with `SMOKE_REFERENCE_OVERLAYS=true wctl run-playwright --config palouse-agriculture --grep 'configured reference overlays'` against an enabled development environment. For optional on-host disk comparison set `OVERLAY_RUN_ROOT` to its run root. The two-layer qualification used a temporary operator fixture; the shipping Palouse preset contains one overlay.

## Quality gates

Frontend lint passed. All 1,133 Jest tests in 130 suites and nine Node tests passed.

The local repository-wide Python run stopped after 5,897 passes and 159 skips at `test_zero_reference_behavior[False]`. The climate parser expected 13 columns and read 12. A separate clean checkout of the pre-overlay master revision `ddd96f205` reproduced the same exception on that exact test. The broad run's receipt also reported a checkout revision change during execution.

The PR's hosted Python baseline stopped in a vector retention test when its runner had insufficient disk reserve. That vector test module passed in the local broad run. The remaining PR checks passed on the implementation head. [Hosted baseline log](https://github.com/rogerlew/wepppy/actions/runs/47463922837/job/145498650977)
