# Forest pin correctness review

Codex reviewed `fix/wepppyo3-forest-pin` against [the native release contract](../../../../docker/README.md) on 2026-12-19 UTC. This is a dependency update. No project setting, saved state, executable or report UI changes. The highest possible claim here is local validation of the reader. See [reproduction](reproduce.md).

## Input and build identity

The remote default branch was `master` at `cccb2e943184c4aa660708f6327f1c2efc369543`. Only CLIGEN station ranking changed after `ee6a64f08`. The upstream default branch was `main` at `3a8cd83dad2941ed29f6b175832a7bbd2c74e8be`. It contains tested `d73f71902f4b4720d9ed04f11320cf97c182a1a9` with identical Git tree `b11a8849a625a24d0e9caea42bd18e8124fff2ab`. Only the interchange binary changed under Linux py312 relative to `fd01cc0`. Its Git blob hashes to `6c12fb0679f34551933e45ef4fcc94258deaad5f2da725f652f6feb7c3e7f023`. The parent preflight exited 1 expecting `0803db0f…` on that binary, before the marker ran.

The publication workflow has no generation header or Forest spec. Only its explicit build argument changed. Both Dockerfiles select the same revision. The startup constant and assertion select the single new digest. The old full pins remain in the December 15 hourly routing brief's consumer replay and publication manifest for historical reproducibility. The canary test checks immutable argument syntax. AgFields and Roads still require the native composition API.

The runtime build used the eleven explicit publication arguments on linux/amd64, including roger/docker 1000:993, from repository root. Production Compose normally supplies the identity arguments and inherits the Dockerfile pin. Worker and wepp1 overrides default to 1002:130. CI passes through `WEPPCLOUD_TEST_BASE_IMAGE` when provided. Leaving it unset exercised the overlay on `ghcr.io/rogerlew/wepppy@sha256:95dc500309f3274d4e8e7f5110c7b8d39e4d4516bf80a1579ad0b3a26836186a`.

## Development boundary

The requested default wctl run created an ephemeral container using image `sha256:808d66b77538183a1eeddd6f58baa7e6db32cfee845d7ddf2c91d20158838ad2` at 1000:993 with a bind from `/home/workdir/wepppyo3`. The bound object hashes to `7f67d3a8e56066d43b2fdb1ffc5360d357d61f2fcc963190c67fe288373702ad`. Broad preflight stopped before pytest on missing Node assets, shape and GeoParquet parser provenance and the comrak import during the database check. Dockerfile.dev defaults to main and development Compose mounts the sibling over the image path. Coordinate any later development rollout and rollback with a matching release tree and application revision.

## Consumer evidence

The retained and fresh manifests in WEPPpyo3 PR #7 cover 171 and 51 files respectively. Their SHA-256 values are `8470a734f06ffa7b594021dc2f8cb47d38f211c7f37589dd8f957fbb1d44a154` and `edcd23f671d3544df85de5d55fb07def820e805af5981f3548c3e3c207591581`. The Forest PR #19 source tree matches `cc7db4e72`. The ten additional HBP controls use producer `e8d59ca6e855082a7eea9e98eb5ebba8a0a2c6c6`, manifest `739a6efa81d4af3b8defc1da50f1a4938c56a62ab2b97b5a71bd1cdfb48d99fb` and decoder `faacf7482424159eaf23c63124f2ea9512cbf1dbb89d6d0f2923b726d584300d`.

| Corpus | Ordered fields | Full catalog | Directory refresh | DuckDB rows |
| --- | ---: | ---: | ---: | ---: |
| Timing | 409 | 23/23 | 23/23 | 3,770 |
| Subsets | 729 | 16/16 | 16/16 | 22,004 |
| Inline | 255 | 10/10 | 10/10 | 19,808 |
| Dry | 240 | 9/9 | 9/9 | 5,556 |
| Fresh Grand Lake | 402 | 22/22 | 22/22 | 3,716 |

The real `_build_catalog` and `_build_catalog_subset` matched PyArrow names, types including Date32, descriptions and applicable units in order. The native scan also matched independently. DuckDB read every value including nulls from the original bytes. Coverage includes empty tables, nullable WQ v2 and the fresh run without optional tc_out. No reader fallback or Parquet rewrite. The physical hillslope water reader returned 32 columns and verified the WAT source fingerprint without modifying the summaries. Grand Lake first-day physical Q was 36.666465759277344 mm. Both annual records matched.

The 79-field TotalWatSed3 check used temporary byte copies of four input tables. With active groundwater the largest daily difference was total soil water on 2000 day 91, 315.40344911627477 versus 315.4034491162746 mm in the subset and inline runs. Both sums were 84136.57181715826. The largest annual difference was 8.88e-16 mm in hill 4 Q for 2001. Both fit the existing floating point bounds. The known disabled-reservoir convention persists. Legacy numeric zero coefficients accumulate recharge after day one (maxima 1.0281600058078766 mm in Grand Lake and 0.9791087210178375 mm in the dry run). Forest stores zero. Independent cumulative sums passed. Keep the native summaries authoritative.

Both column and Parquet APIs with automatic and explicit HBP selection matched the independent decoder on the fresh 365 days and 10,590 control dates including 6,574 HBP 2.2 rows. Checks include leap dates, common-year padding, water, five sediment classes, deposition, groundwater and seepage. The controls include Fortran hourly and SRC3 2.1. Single-source composition preserved dates and runoff for daily 2.0 and SRC3 2.1. Both the AgFields header and weighted writer refused interval 2.2, leaving no output.

## Image and startup checks

| Local tag | Docker image ID |
| --- | --- |
| `wepppy-forest-pin:test-pzlddp0v` | `sha256:a90e1ffd0769f58a6d180c104db10ddc5b993ec910d35083968d9da7b3e61417` |
| `wepppy-forest-pin:runtime-pzlddp0v` | `sha256:2bdd7091a3bb30f15e970bdb6b7ec4836dcf692b1a600930151e41552c609747` |

Linux amd64, Python 3.12.13, PyArrow 23.0.1 and DuckDB 1.1.1. Direct checks ran as 1000:993 on runtime and 1000:1000 on test, with primary group only and umask 0022. Worker handoff also passed as 1002:130 on the runtime image. This verifies access under that identity without claiming a separate host build. Scratch mounts covered /tmp, /wc1, /geodata and generated web assets. Fixture copies and probes were read-only. Both image runs produced identical catalog counts, daily comparisons and HBP results. All three input manifests passed again afterwards.

Both images used `/opt/venv/bin/python` and the single `wepppyo3.pth` entry through `/workdir/wepppyo3`. Under the resolved directory `/opt/vendor/wepppyo3/release/linux/py312/wepppyo3/` the imports were `__init__.py`, `wepp_interchange/__init__.py` and `wepp_interchange/wepp_interchange_rust.so`. Startup and reader probes reported the verified Git digest above. The loaded WEPPpy code came from `/workdir/wepppy`, baked into the runtime and mounted from this checkout in CI. No host native package or native import override was present in any candidate acceptance run.

The isolated worker used the Compose Python preflight and `--`. The web check ran the development entrypoint through bundle generation, the same Python preflight and Whitebox import. Both handed off to echo with the approved binary. Both exited 1 before handoff with the previous package under its own configured root (expected new hash, found old hash) and separately with a wrong root (unexpected origins). Missing packages and malformed inputs remain subject to existing API and parser checks. The test Compose sleep command alone performs no validation. Production Compose web specifies Gunicorn directly, so these checks do not establish that every web deployment invokes the script. No job, server, Docker socket or production secrets were needed.

## Focused gates and limits

The candidate Compose project used the same test image ID at 1000:993, no supplementary groups and only candidate source plus read-only Git metadata in the pytest runner. The focused wctl selection passed 285 tests and skipped two. The canary Compose render contract passed separately on the host with Compose v2. The optional pass_pw0 dataset was absent. All eight stubtest modules and the test-stub checker passed.

A read-only web source mount initially prevented status_stream.js generation. A disposable writable static/js directory fixed this. Omitting Redis initially caused 13 AgFields lock failures. Starting the isolated dependencies resolved them. The parent archive with its matching previous package reproduced both failures, including the same 13 tests. A separate sandbox with the installed development image and the development bind mounted read-only confirmed failure before handoff. That older package lacks ag_fields_hbp_header, hbp_physical_day_calendar, hillslope_chemistry_to_parquet and palouse_surface_conductivity.

Local validation covers the dependency and readback. There was no Forest execution through the WEPPpy runner, UI or full-stack qualification, publication or deployment. No medium or high correctness findings remain in the dependency change.

With image-owned browser assets and the disposable database initialized, the isolated broad preflight and all 10 startup tests passed. These overlap the 285. The startup file also passed five unchanged-order iterations and the per-file isolation check. No shuffle plugin was available. The offline reader probes logged expected Redis connection refusals from NoDb initialization. They did not require a shared cache or lock service. The CI project used its own Redis for the stateful tests. No full-suite or randomized isolation claim.

The workflow generator check passed using the existing virtual environment (system Python lacked YAML). The README spelling preview found only a pre-existing spelling outside the edited paragraph.
