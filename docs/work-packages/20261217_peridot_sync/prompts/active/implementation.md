# Install and track every Peridot revision in WEPPpy

## Purpose and context

WEPPpy launches four executables from wepppy/topo/peridot/bin. Peridot is the sibling Rust repository at /workdir/peridot. Operators must be able to identify the exact source and detect drift after any commit.

## Progress

- [x] 2026-12-18 00:26 UTC — Checked container hashes and fast-forwarded the clean Peridot checkout to aae724c.
- [x] 2026-12-18 00:29 UTC — Committed the producer handoff, lock and public drift check at d99d1bf.
- [x] 2026-12-18 00:31 UTC — Fresh build verified. All 29 Peridot tests passed.
- [ ] Install locally, inspect generated artifacts and record validation.

## Surprises & Discoveries

The old three-file copy instructions omit subfield_channel_connectivity. The previous Cargo.lock was ignored. The producer now tracks it. Tests need a separate target because two historical executables are tracked.

## Decision Log

2026-12-18 UTC — Require exact revisions for every commit, including governance changes. Equivalent logic cannot identify the installed build. Keep public checks read-only and preserve the normal review path.

## Milestones and concrete steps

First update Peridot AGENTS.md and docs/operations.md and check the public WEPPpy manifest on main pushes. Commit before building so the source ID includes governance. Then from the WEPPpy task root run python3 tools/peridot_release.py install /workdir/peridot and check the manifest beside the executables. Use a fresh locked Cargo target and record its inputs. Validate mismatched revisions and damaged bytes before advancing the local checkout by fast-forward.

## Validation and acceptance

Run cargo test --locked --release --test wbt_bieger_width in Peridot and wctl run-pytest tests/topo in WEPPpy. Run the new executables on disposable fixtures via wctl exec weppcloud. Check generated slopes, tables and connectivity and compare the actual executable hashes with the manifest.

## Idempotence and recovery

Recheck without rebuilding using the check command. Rebuild only from clean source. Restore the previous complete binary set and manifest from the preceding WEPPpy commit if verification fails. Never use a saved user run as a fixture.

## Outcomes & Retrospective

Local output qualification pending. The slope rounding test failed on the original checkout as well as the candidate. Record remote integration separately.

Initial plan written 2026-12-18 UTC to bind the two local changes to a single acceptance test.
