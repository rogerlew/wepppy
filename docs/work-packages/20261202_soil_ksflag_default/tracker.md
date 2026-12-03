# Generated soil ksflag tracker

The operator approved the module-aware default on December 2, 2026. Independent contract reviews and the accepted scope are recorded in checkpoint `c0ede5741`. [Contract decision](artifacts/20261202_contract_decision.md)

The three soil build and artifact test modules passed 277 tests. The single-OFE Disturbed matrix passed all six crop/forest shared-source cases for 7778, 9002 and 9005, using both source flags. The SSURGO, named preset snapshot and Soils control run passed 34 tests. A separate historical flattened snapshot initialized to 0, and new plain and Disturbed snapshots initialized to 1 and 0 respectively.

The final targeted run passed all 21 cases, including standalone SSURGO defaults and the five-OFE Disturbed agricultural hillslope. Its converted component had flag 1, while the combined and prepared hillslope headers were both 0.

The broad suite stopped after 341 passes and 27 skips in the PRISM dewpoint test because the validation image’s native climate binding lacks `raw_tdmean_c`. The same test passed separately with the paired `c42f58f` binding. The broad suite has no complete pass. Focused acceptance exercises the generated soil files directly.
