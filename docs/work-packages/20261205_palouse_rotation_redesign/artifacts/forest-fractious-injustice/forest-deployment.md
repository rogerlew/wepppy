# Forest deployment of Palouse Agriculture and WEPP-WQ beta 5 revision 3

Forest began the deployment at 02:14:44 UTC on December 6, 2026, after all 405 post-vendoring output comparisons matched the qualified study. Live verification finished at 02:17:24 UTC. This receipt covers service deployment. The watershed rebuild has its own job receipts.

| Component | Verified revision or SHA-256 |
| --- | --- |
| Forest serving branch `deploy/forest-configured-overlays` | `2ffe1f959cb22d0deca5fa0e34a7cbdeec1ac9bf` advanced to `17a57ad32a18706bf08ebdcf566bce45dad5af0b` |
| Qualified WEPPpy source | `e03ccb177add50c9d939a459f88c77452e463ca5` |
| WEPPpyo3 source / running Linux Python 3.12 extension | `4ca542e3456718f3a6303b96549ab2fbb42860da` / `b3ec18bc8f961b43b06bdc14f9dc76d28553f841bb8550005a6cf0c60160caf4` |
| WEPP-Forest build source | `012b046940bfc80fb3465aa97d5135b56df88df1` |
| Watershed executable | `f5fe1e69c488f3074c1d7a5d292dc87cbf5075a22341f9df16015209760f25af` |
| Hillslope executable | `5aaf5c34f9f96448a62e13b5072e1d380455108e1ef5257c54d426546e2108ad` |
| Serving Python image | `sha256:27f3c409f45318dff99756cd854b7a03395f406da82c26dd3c0b6f9efbd4135b` |

All 108 candidate paths were accounted for. Runtime files, project configuration, geospatial data, model binaries and Usersum sources matched the qualified candidate byte for byte. Four repository documentation files retained additional Forest material. The complete installed native package matched the 20 files in the pinned release. Its Python initializer and interchange extension were the two changed files.

## Operational readback

Operators used Forest’s existing `/var/tmp/forest-pr763/wctl` launcher and its three Compose files. They stopped submissions, checked the shared queues, stopped the remaining consumers, advanced the serving branch and replaced the two native files atomically. All 15 Python service containers returned with their previous container IDs, images, identities and mounts. These comprised WEPPcloud, rq-engine, the default, batch and fork-archive workers, query-engine, scheduler, profile-playback, browse, dtale, download, metquery, elevationquery, wmesque and wmesque2. Six default workers, four batch workers and one fork-archive worker were idle at handoff. The queued, started, scheduled and deferred registries were empty.

The serving batch worker loaded the new native extension and verified both executable hashes and revision 3 role sidecars. The resolved project preset included `palouse_ag`, the beta 5 executable and the CAF overlay. The default worker prepared temporary soil decks from SSURGO map unit 68563. Its surveyed upper layer had conductivity 32.4 mm/h. The resulting surface values were 1.914689 conventional, 17.157344 mulch and 32.4 no-till. Both deeper horizons retained 32.4 mm/h in all three preparations.

The HTTPS proxy, rq-engine and application homepage passed. The public CAF guide rendered the new rotation guidance, and the release page rendered the revision 3 section and watershed checksum. [CAF guide](https://forest.tail305ec9.ts.net/weppcloud/usersum/view/weppcloud/palouse-agroecological-classes.md) · [Revision 3 notes](https://forest.tail305ec9.ts.net/weppcloud/usersum/src/wepppy/weppcloud/routes/usersum/vendor/wepp-forest/release/wepp_261204_wqbeta5_release_notes.md#revision-3)

## Paired rollback on Forest

The operator receipt, original complete native package, before/after service inventory and readbacks reside under `/var/tmp/forest-palouse-frequency.HUqC4g5f`. The receipt records the exact services and Compose paths. The original native extension SHA-256 was `94da623c1a9747a73606f1cccd05de2ab5cc41dffca50327ecd63bbe86833164`.

1. Use the recorded launcher to stop WEPPcloud, rq-engine, scheduler and profile-playback. Allow active jobs to finish, verify the shared queues are idle and stop the other 11 named services.
2. With the deployed revision at the head of the serving branch, revert `17a57ad32a18706bf08ebdcf566bce45dad5af0b` there. Compare the resulting tree with the recorded predecessor. This restores its matched WEPP binaries, role sidecars and application preflight.
3. In the receipt directory, run `python native_install.py restore` to atomically restore the original initializer and extension in the existing release bind. Run `python native_install.py restore verify` to compare all 20 files with the retained package.
4. Start the same 15 services through the recorded launcher. Verify service identities, the previous native hash, the matching role sidecars, the public health endpoints and the RQ workers before resuming submissions.
