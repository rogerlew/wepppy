# Station performance tracker

2026-12-23 01:56 UTC. [Active plan](prompts/active/implementation.md). Baseline 702316f631d4079865549fa94a0d0181a1e4be54. Flask receipt a58f94c94a744bbf96c100e657eaefd5. Mill Creek test centroid, 2015 catalog, saved Dayton station, disposable Climate files. The first of three live GETs took 17,564 ms. Median 3,695 ms. Distance median 147 ms over 12 reads. With the recorded provider values the median heuristic GET took 142 ms across 12 reads.

2026-12-23 01:59 UTC. Both independent reviews accepted. Contract ancestor 4c04a1564dec9147aaa7349cba68663e19f967ae.

2026-12-23 02:06 UTC. Correctness and integrity reviewers accepted the base implementation after legacy-state and catalog fallback fixes. Forest affected suite passed 715 with 18 skips (68dbb607d6cc47c99fb198b7aa3921cb). Live USGS first 6,415 ms, repeats 12.568 ms. Closest repeats 4.902 ms (08e124761d4e4f93b41ad351cc440b77). Cold latency remains high.
2026-12-23 02:09 UTC. DEM-first amendment approved by the operator and both reviewers. [ADR-0188](../../adrs/ADR-0188-station-centroid-dem.md). Contract ancestor 475dd36470e92531dd5baa2594545fb326a45398.

2026-12-23 02:16 UTC. Both reviews passed after projection handling and diagnostic redaction. See [correctness](artifacts/20261223_correctness_review.md) and [security](artifacts/20261223_security_review.md). Forest affected tests passed 737 with 18 skips, including the generated Dayton CLI header and the orthographic projection case. Receipt ea7393790e4a4dd592582d1e7f29eb9c. Forest DEM timings d0e8bb1e5b5042bbbe29c1121257df2b and detached 702316f63 fresh-project timings e81fb6381f7748e1bd6cd044e47a2c2f. Review fixes after timing only affected errors and invalid cached input. The CLIGEN module grew by 30 source lines to keep immutable shortlist caching beside the catalog reader. Its longest function stayed at 270 lines.
