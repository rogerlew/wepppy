# TRACE-01 correctness and user experience

On December 22, 2026 UTC, trace_contract independently approved the intended behavior at 14:00 and reviewed the implementation at 14:09. Verified 2713b1080 → 4e61f4de2 → implementation ef6a2ce53. No blocking findings. Clarified the warning for a dormant invalid cutoff. The control follows the existing WEPP Exec card and Snow field conventions.

## Evidence

- Isolated wctl pytest passed 730 tests covering the installed Forest pair, Pure controls, WEPP and Bootstrap routes, parser and grouped updates, run page and Usersum. Worktree receipt 3f012c432ce54513a7dc83cfb4727cda. The isolated test image used the pinned Comrak wheel from the worktree test directory.
- All 76 tests in tests/microservices/test_wepp_admission_persistence.py passed using the host environment, pinned multipart and Comrak wheels and disposable Redis. Includes real Wepp reload, request omissions, rejection before changes and both no-prep paths.
- Chromium exercised the rendered WEPP control with the real controller, form helpers and a stub job transport. Verified card visibility, saved cutoff, checkbox and executable switching. Template tests include unrelated controls and malformed values. A Jinja constant-folding failure with infinity was fixed before the final rerun.
- Frontend lint, 1,168 Jest tests, 11 Node tests, bundle build and syntax check, Usersum links, Wepp stubtest, test stub checks, ADR metadata and broad exception checks passed.
- Repository-wide wctl pytest could not start. The local Node install differs from the lockfile, the test image lacks both parser provenance bundles and the database check cannot import Comrak. No broad pass or live deployment claimed.

## Artifact acceptance

In tests/wepp_runner/test_forest_runner.py, test_source_attribution_reroute_and_retirement prepared the actual watershed TOML and rerouted the same hillslope with shipped Forest 261222. Off omitted the tracing keys and annual file. At 0 kg, annual delivery in the synthetic storm was 4,816.457 kg. A 20,000 kg minimum yielded zero attributed delivery. Both annual files recorded the selected threshold. Turning tracing off retired the annual file and its catalog entry. Hillslope controls and hashes of all other routed outputs stayed unchanged. These results verify accounting and give no site-specific cutoff recommendation.
