# December 10 executable and reader qualification

Three hillslopes fed one watershed through the WEPPpy hillslope and watershed runners. All three study cases used Pullman forcing, map unit 68563 and three simulation years. The cropped hillslope used treatment 223 regenerated from the current catalog. The buffer case used a 10 m grass toe across a 135.9 m field. The soil chemistry file for the toe explicitly set top-layer nitrate to zero, requested native initialization in the next layer and set the deeper concentrations to 3 mg N/kg. The crop used native initialization throughout. The TOML tables were deliberately written in reverse physical order before running both the native host and the WEPPpy reporting readers.

| Case | HBP schema (hillslopes 1, 2, 3) | Routed channel rows | Pass rows | Daily chemistry layer rows | Reported cropped fraction |
|---|---|---:|---:|---:|---:|
| Beta 6 crop | 2.0 | 1,095 | 3,285 | 10,950 | 1 |
| Beta 6 crop and grass toe | 2.0, 2.1, 2.0 | 1,095 | 3,285 | 21,900 | 0.92641648 |
| Dated hydrology alias | 2.0 | 1,095 | 3,285 | 0 | — |

The Forest release's budget checker processed the full connected ledger for each crop case with its actual OFE count. Both N and P met daily, per-segment period and whole-hillslope criteria. External burial was zero on every day for each constituent and segment. All 1,095 grass-toe days received zero fertilizer. The diagnostic replay reproduced each cropped hillslope's complete production daily chemistry file byte for byte.

A second case used the committed Forest return-only witness from `tests/test_hbp_return_components.py::test_return_only_hillslope_pass_reaches_watershed`. The beta and the dated alias each generated three HBP 2.1 shards from the 2016 hillslope, routed the full leap year and wrote 366 channel and 1,098 pass Parquet rows. The January 1 source contained 155.439362 m³ of return flow and zero rainfall runoff and rainfall peak. For each pair, the pass Parquet recovered 155.439362 m³ of volume and the channel Parquet reproduced the positive upstream inflow recorded in native channel output. These three replicated hillslopes test routing and interpretation, not a physical catchment forecast.

Isolated instances of the development Compose web and RQ worker services, both UID 1000/GID 993, passed the startup preflight with the staged py312 reader at the digest specified by the beta 6 release sidecar. The [receipt](native-runtime-receipt.json) records executable and reader identities, budget residuals and native and converted output digests. The study component used generated controls, the production readers and the local revision 6 forcing archive. This qualification covers preparation and local execution; project creation, queue orchestration and deployment have separate evidence.
