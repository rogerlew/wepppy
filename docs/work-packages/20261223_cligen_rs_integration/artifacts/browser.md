# Config Builder browser smoke

**Passed on 2026-12-24 at 05:22 UTC.** Chromium 141.0.7390.37 ran headless
under Playwright 1.56.1 against the candidate working tree based on
`6c206371a`. All four Builder descriptions, thirteen validation requests and
one creation request reached the candidate FastAPI application. Descriptions
and validations returned 200. Creation returned 201. No uncaught browser
exceptions occurred.

## Results

| Case | Browser observation and readback |
| --- | --- |
| No roles, 1366 × 900 | Both selectors were visible. The initial values were `cligen532` and `prn`. Switching to Rust by keyboard enabled Parquet. Selecting it preserved `vanilla_cligen`, `cligen-stations-2015` and `wepp_260803`. Switching back to Fortran restored PRN and announced the reason. Reselecting Rust and Parquet, then clicking Create project, sent an idempotency key. Both the parsed temporary `config.cfg` and the manifest recorded `cligen-rs-6.0.0` and `parquet`. Chromium followed the returned URL to a fixture page. |
| PowerUser, 390 × 844 | The same switching and validation sequence worked. The test injected a stale-schema 409 on creation and removed the inventory from the refreshed description. Both previous values stayed visible. The CLIGEN message appeared and creation and generator selection stayed disabled. |
| No roles, 390 × 844 | With the inventory removed from the initial description, the new controls stayed hidden. Validation succeeded with both keys absent from the review. |

At both widths the Rust and Parquet review showed K10, the automatic 12345
seed, GridMET, Daymet, PRISM and the MACA and EDDE exceptions. The document
fit horizontally. The registry revision was
`bfb07ff8d56fd7f5400b95fa3560d071386881015e59dd7e24fe4836be0b2016`.

## Method and limits

The candidate mounted read-only in an isolated `wctl run` container.
`build_controllers_js.py` generated the production bundle in a temporary
directory. The route test Jinja environment rendered `config_builder.htm`
and its base template. Playwright used the candidate Node dependencies and
the existing Chromium runtime from the Palouse QA checkout. It intercepted
all browser requests on a reserved test origin. A temporary file bridge
forwarded Builder requests to the
[Builder route fixture](../../../../tests/microservices/test_rq_engine_builder_routes.py)
with the project reader and Builder writer enabled. The registry, validation,
creation handler and file writers were real. The test used fixture tokens,
claims, Redis, registration, Ron and a disposable run directory. It blocked
heartbeat and recorder traffic.

This verifies the browser interaction and saved selections. It does not
exercise deployed assets, login, CSRF enforcement, live project permissions,
a production run page, queued climate generation or model execution. The
temporary bridge, rendered files and screenshots stayed outside the checkout.
