# Replay Topanga with Forest 261220

## Purpose and context

Measure how often small changes in conductivity and cover move runoff, peak and sediment delivery in an unexpected direction. Reuse the 14 December Rust study at /workdir/wepp-forest-rs/docs/work-packages/20261214_topanga_mutations and the frozen cases in /workdir/hand-to-mouth-fixed-census-20261006-v2. Follow docs/prompt_templates/codex_exec_plans.md.

## Progress

- [x] 2026-12-20 05:48 UTC. Verify the release digest and locate the historical event ledgers.
- [x] 2026-12-20 05:56 UTC. Replay five binaries and check the Rust and Fortran recorders.
- [x] 2026-12-20 06:01 UTC. Recount transitions, check size and adjacent dates, inspect seven rendered pages and three figures.

## Surprises & Discoveries

The daily output matched across all Rust binaries. Peak ties explain the increase on shared dates relative to 261210. The 261219 name covers several releases. Commit 7b6645ae1 contains the immediately preceding 1.3.0 release.

## Decision Log

On 20 December Codex chose to compare 1.3.0 directly and use older archived pairs for context. Retain the original peak definition and event precision so a change of units or rounding cannot masquerade as a model change.

At the user’s request Codex added effect-size screening on 20 December. Keep the historical flags, vary relative and absolute limits, and repeat on adjacent days to distinguish daily timing from persistent changes. See package.md, “Interpreting noise and effect size”.

## Plan of work and acceptance

First verify wepp_runner/bin/wepp_forest_rs_261220_hill with sha256sum against its JSON and stage 1,368 verified histories. Translate the legacy control file to hourly TOML. Use Cargo to attach the earlier study's event recorder to a scratch export of release source 47cd1fc7 and compare daily output with the shipped binary. Next use the WEPPpy Python environment with pandas, PyArrow and Matplotlib to pair original trials by date and hillslope, classify direction including ties and count transitions on shared eligible pairs. Reconcile totals with archived CSVs. Deliver three figures and inspect PDF pages and source data.

## Recovery and evidence

Use a fresh work directory under /workdir for retry. Keep scratch builds, logs and event ledgers separate from the source inputs and production executables. Record final commands and evidence here.

## Outcomes & Retrospective

Run bash run.sh in docs/work-packages/20261220_topanga_mutations to reproduce on this host. The completed run at /workdir/topanga-261220 has 324,613 current events and 258,179 outer-joined trial dates. The DuckDB recount agreed with pandas. The release recheck retained 21 runoff, 71 peak and 11 delivery responses. The report and candidate lists are linked in package.md.

Revised at completion to record the added noise analysis and verification evidence.
