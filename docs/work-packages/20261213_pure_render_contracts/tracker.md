# Pure control render test tracker

[Package](package.md) · [ExecPlan](prompts/active/implementation.md)

## Task board

- [x] Identify callers and measure the original module.
- [ ] Verify a working baseline and extract related cases.
- [ ] Compare coverage, run fixture consumers and exercise the broad gate.
- [ ] Check documentation and record the outcome.

## Decisions and progress

2026-12-13 23:16 UTC. Preserve the file selector used by developers and the four exact selectors in `tests/ci_browser_runtime.py`. Keep both Jinja fixture scopes. The default image failed to import comrak during 300 setups. Retry with the existing comrak validation image.
