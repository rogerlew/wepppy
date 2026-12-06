# Boundary delivery tracker

Qualified on Forest on 2026-12-06 UTC. The geographic contract preceded asset generation. The serialized polygon, map label and user guide are updated.

| Check | Result |
| --- | --- |
| Source integrity and regeneration | `python tools/build_palouse_boundary.py --check` reproduced the committed GeoJSON from the pinned GeoTIFF. |
| Shape and inclusion | Valid convex polygon, 45 vertices, full transformed hull coverage, 0.0051% area increase, maximum measured boundary deviation 30.2 m. |
| Map and processing checks | 17 scoped tests passed, covering the map bootstrap, an actual Palouse preset at Ritzville and Portland, and intersection policy cases including edge contact. |
| Visual review | [Northern mask detail](artifacts/northern-mask-detail.png) and [corner comparison](artifacts/corner-mask-detail.png) show the selected crop pixels beneath the revised outline. |

Run `wctl run-pytest --profile python -- tests/nodb/test_channel_boundary.py tests/weppcloud/routes/test_pure_controls_render.py -k 'palouse_agriculture_shipped_region or geometric_policy or run_bootstrap_uses_saved_preset_for_boundary_and_credit' -q` from the worktree. The default Forest development image lacked the pinned `comrak-ext` dependency during template fixture setup. The passing run used the local validation image with the repository's required version 0.2.8.
