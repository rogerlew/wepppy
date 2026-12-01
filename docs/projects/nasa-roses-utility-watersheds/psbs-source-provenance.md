# WEPPcloud source for the NASA utility-watersheds pSBS batch

The local research branch `research/nasa-roses-202606-psbs` starts at `90f74b5f16a24ca2bafb82c14a3c65589025d30b`. This is the wepp1 checkout associated with the final retained treatment runs and most scenario outputs in batch `nasa-roses-202606-psbs`.

On December 1, 2026, we compared modification times of retained watershed loss files under `/geodata/wc1/batch/nasa-roses-202606-psbs/runs` with the most recent preceding HEAD reflog entry for `/workdir/wepppy` on wepp1. For the baseline we checked `wepp/output/loss_pw0.txt` under each leaf. For scenarios we checked the same file below `_pups/omni/scenarios/{undisturbed,prescribed_fire,thinning_40_75,thinning_65_93}`.

| Retained output | Artifact dates (UTC) | wepp1 checkout at file modification | Files |
| --- | --- | --- | ---: |
| Baseline | July 6–7 | `ac28941c87bf95b80ea6cb2e7a2a2985c825a143` | 6 |
| Baseline | July 6–7 | `6068404eeefd7d989373987f7c4fc13dc35efe5d` | 86 |
| Scenario | August 7–10 | `1c66157481aa6b6602e21dfc316cef682fd82870` | 89 |
| Scenario | August 7–10 | `90f74b5f16a24ca2bafb82c14a3c65589025d30b` | 283 |

OR-18 provides an independent check on the August timing. Its Omni log records completed watershed runs for both thinning treatments and prescribed fire on August 8. Its August 31 run metadata describes a subsequent failed WATAR attempt. The two August checkouts have identical versions of `wepppy/nodb/batch_runner.py`, `wepppy/rq/batch_rq.py`, `wepppy/nodb/mods/omni/`, and `wepp_runner/`.

These associations identify candidate source revisions. Artifact modification times and a host checkout cannot establish the code loaded by an individual worker or its complete runtime environment. The July project report also predates the retained August scenario runs. Cite the relevant stage and full commit when using this reconstruction. [July project report](july2026-nasa-roses-weppcloud-summary-report.md)
