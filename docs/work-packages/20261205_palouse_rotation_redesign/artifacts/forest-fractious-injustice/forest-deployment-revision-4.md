# Forest deployment of WEPP-WQ beta 5 revision 4

Forest advanced from `41b0c57159ab5089a12b712a50c975e08da4f131` to `1f76e1e532d8c91de8dc834036177ded7da284d9` at 05:27 UTC on December 6, 2026. The ten release files matched the canonical WEPPpy merge `d3a7c07c98744430bd2c39e8d9b57317212e4daa`. The matched executables, their sidecars and three Usersum vendor sources also matched the native Forest default branch at `f1a23b1660e28585a7476eaf165a5ccbca21d0aa`. [WEPPpy release PR](https://github.com/rogerlew/wepppy/pull/798)

| Verified file | SHA-256 |
| --- | --- |
| Watershed executable | `0ddc851517c0a2f1ba8e8f39c7e344599c46a9ffabee1947e99eb7236e9f62d7` |
| Watershed sidecar | `536faaba50f7f181598c8ff65f408989c3f2d7e4ca84f11f0ccf633eab53c13f` |
| Hillslope executable | `3a2f358bbc0e2cea794f7e2286824f7848940467fbd7ebb0f2cd8e294af3e0f1` |
| Hillslope sidecar | `aba93b181f19c6146a9ca924c9c6860e6d82f68e9eafc38d8ecd4cb9f95a1427` |

All 45 post-vendoring RQ jobs completed. Their 1,305 raw physical outputs, 45 daily chemistry outputs and 44 full-precision ledgers reproduced the accepted run. All 88 regional and frequency nitrogen and phosphorus budget checks passed. The revision 3 study owner confirmed all 14 scenarios were terminal, the 14-row report opened and its archive matched all 38,679 compared paths. Thirteen scenarios completed and treatment 212 had a recorded native failure. Both release executables also completed a three-year staging smoke test.

At cutover, all 11 local RQ workers were idle. The operator held the shared dequeue fence during the source update and checksum verification. WEPPcloud, the default worker, the batch worker and the fork/archive worker each read all ten release files from the serving checkout and validated the role, executable permissions, digest, native revision and chemistry commit in both sidecars. All 28 Compose container IDs, start times, image IDs, runtime users and selected source and data mounts matched their preflight records. Redis used `/home/workdir/wepppy-eu-run-recovery/.docker-data/redis` and PostgreSQL used `docker_forest-postgres-ssd`.

After cutover the RQ suspension and release fence were clear. Public proxy and RQ health, the web home, the Palouse guide and the revision 4 release page returned HTTP 200 and passed content checks. The study operator was cleared to submit the independent watershed rerun. [Revision 4 release notes on Forest](https://forest.tail305ec9.ts.net/weppcloud/usersum/src/wepppy/weppcloud/routes/usersum/vendor/wepp-forest/release/wepp_261204_wqbeta5_release_notes.md#revision-4)

The operator receipt directory is `/var/tmp/forest-palouse-rev4.5F8QzT4W`. For rollback, coordinate with the active study owner, allow current model work to finish, and fence dequeue while reverting the release-only deployment commit on the same Forest branch. Compare the ten paths with the recorded pre-cutover commit and verify both revision 3 sidecars, executables and the public release notes before resuming jobs.
