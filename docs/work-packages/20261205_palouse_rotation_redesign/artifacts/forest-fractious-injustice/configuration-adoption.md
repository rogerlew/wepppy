# Configuration adoption rehearsal for fractious-injustice

On December 5, 2026, the named Forest project's 11 parent NoDb controllers and sealed configuration were copied to the same logical run path in a disposable worker with its own Redis instance and run-root mount. The rehearsal used source revision `e03ccb177add50c9d939a459f88c77452e463ca5` and the reproducible manifest timestamp `2026-12-06T02:20:00+00:00`. The live deployment has its own revision and adoption time. The results below describe the isolated copy.

| SHA-256 | Before adoption | After rehearsal |
| --- | --- | --- |
| Sealed Palouse config | `928640adf73c2c0a75a0cff55dc58459b3fc2759f88b60a6f6e7ebca42cdd604` | `4c4e1412848b551a9611765f4fb93b53859caeb48bbb6038af7633c78597a8b5` |
| Config manifest | `690bde06bad9d6d104a83d13601245b8b7526d1c9a12de37ac2cfd8179617032` | `829639a44afc43f00eb9a2a0514a61e93e605239c821b7035cc2203b3233bcbc` |

The source manifest recorded the Palouse Agriculture preset and zero query overrides. Resolving the current preset changed three groups of values. Both `nodb.mods` and `capabilities.mods` gained `palouse_ag`. The selected executable changed from `wepp_261202_wqbeta4` to `wepp_261204_wqbeta5`. The map gained the CAF 2017 overlay, legend and attribution. Comparing all other resolved settings produced zero differences. [Preset resolver](../../../../../wepppy/nodb/project_config_snapshot.py)

The first application replaced one config/manifest pair, updated the stored module list in 11 controllers, recorded the overlay on Ron, updated Wepp's saved binary and created `palouse_ag.nodb`. Each existing controller's remaining serialized fields matched its original fingerprint after excluding NoDb's internal modification time and size. This covered the watershed, geometry selections, climate settings, baseline landuse assignments and all six prior Omni definitions. The second application replaced zero config files, updated zero controllers and created zero controllers. Both invocations exited successfully. Existing parent and scenario outputs still required regeneration and scientific verification.

## Reproduce the configuration check

Use an isolated copy of the original parent controllers, `nodb.version`, manifest and sealed config, mounted at `/wc1/runs/fr/fractious-injustice` in the application worker with private Redis. Run these commands from the evidence directory with the application Python environment. The script pins this one project, its source digests and retained controller fields. Its SHA-256 is `ab93932ac40534e6b772fba46b17f52505d28e006527c320b7ddfed4bafdd4a2`. [Reviewed one-run utility](adopt_fractious_injustice.py)

```bash
revision=e03ccb177add50c9d939a459f88c77452e463ca5
adopted_at=2026-12-06T02:20:00+00:00
python adopt_fractious_injustice.py check --revision "$revision" --at "$adopted_at"
python adopt_fractious_injustice.py apply --revision "$revision" --at "$adopted_at"
python adopt_fractious_injustice.py apply --revision "$revision" --at "$adopted_at"
```

The utility verifies the supported WQ binary and pinned CAF digest before comparing the original project with the resolver output. It uses the configuration lifecycle lock and the production config recovery journal for the pair replacement. It holds distributed NoDb locks around the parent controller changes. An interrupted invocation can resume with the same revision and timestamp after the lock owner exits. The live operator needs a quiescent project, its verified backup, and the actual deployment revision and timestamp. Model jobs and child regeneration have their own evidence. [Config journal and lifecycle guard](../../../../../wepppy/nodb/project_config_update.py) · [NoDb mutation contract](../../../../schemas/nodb-persistence-concurrency-contract.md)
