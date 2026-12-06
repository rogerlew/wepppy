# Boundary delivery tracker

Completed locally on 2026-12-06 UTC. The geographic contract preceded asset generation. The serialized polygon, map label and user guide are updated.

| Check | Result |
| --- | --- |
| Source integrity and regeneration | `python tools/build_palouse_boundary.py --check` reproduced the committed GeoJSON from the pinned GeoTIFF. |
| Shape and inclusion | Valid convex polygon, 20 vertices, full transformed hull coverage, 0.0669% area increase. |
| Map and processing checks | 17 scoped tests passed, covering the map bootstrap, an actual Palouse preset at Ritzville and Portland, and intersection policy cases including edge contact. |
| Visual review | [Comparison map](artifacts/boundary.png) shows the cropping region, former outline and mapped towns. |

Run `wctl run-pytest --profile python -- tests/nodb/test_channel_boundary.py tests/weppcloud/routes/test_pure_controls_render.py -k 'palouse_agriculture_shipped_region or geometric_policy or run_bootstrap_uses_saved_preset_for_boundary_and_credit' -q` from the worktree. The default Forest development image lacked the pinned `comrak-ext` dependency during template fixture setup. The passing run used the local validation image with the repository's required version 0.2.8.
