# Peridot release procedure

## Every commit requires a WEPPpy update

The Peridot author owns a paired WEPPpy update after every commit, including documentation, tests, licensing and merges. A new commit supersedes an outstanding candidate. Rebuild for its exact SHA before closing the handoff. The crate version can stay unchanged for months and past partial copies left connectivity on a different build. Never waive the update on the basis of equivalent runtime logic.

The [release manifest](../../wepppy/topo/peridot/release.json) records the source SHA, Cargo.lock digest, Rust compiler, versions and SHA-256 hashes for all four executables used by [the runner](../../wepppy/topo/peridot/peridot_runner.py). The standalone roads trace CLI is outside that set.

## Build and qualify

Use a WEPPpy task worktree with a clean binary directory and the trusted Peridot checkout on the release build host. Fetch Peridot main and confirm the intended commit. Use the committed lockfile and the existing Rust, GDAL and PROJ toolchain. From the WEPPpy worktree run the following.

```bash
python3 tools/peridot_release.py install /workdir/peridot
python3 tools/peridot_release.py check --source /workdir/peridot
wctl run-pytest --profile python -- tests/topo --maxfail=1
```

The installer uses a fresh Cargo target, checks all four versions and stages the full set before replacing any file. It writes the manifest last. After interruption, rerun the installer or restore the entire previous set and manifest together. Never install individual files into a live worker. Commit the four binaries and manifest together with the verification evidence.

In a container consuming the candidate, run the following checks with matching Peridot fixtures mounted. The smoke test creates disposable runs. It checks TOPAZ and WBT tables, Bieger width and slope output, subfield tables and their connectivity report. Saved runs stay untouched.

```bash
wctl exec weppcloud python3 tools/peridot_release.py check
wctl exec weppcloud python3 tools/verify_peridot_outputs.py
```

## Publication and recovery

After Peridot main advances, run `python3 tools/peridot_release.py check --upstream` against the WEPPpy candidate. This requires exact public main equality. Local ahead-of-main builds can pass the source check while publication remains pending. If a merge changes the SHA, rebuild and repeat verification. Record both commits and generated-output results. Submit through the normal WEPPpy review process and rerun the Peridot WEPPpy sync workflow on current main after WEPPpy master advances. That read-only workflow checks the published manifest and binary hashes. A failure keeps the handoff open.

For rollback, revert the paired WEPPpy release as a unit and repeat both container checks. Track the upstream mismatch until a corrected release is verified. Local installation, publication and production rollout are separate claims.
