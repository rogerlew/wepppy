# Independent nitrogen ablation outside the Palouse

Five ordinary native decks tested the singular ammonium partition correction (U1) and the stable organic nitrogen precision correction (U2) separately against the released beta 5 revision 3. The controls were the three-year Grand Lake legume, low-P and enriched-P cases, Nebraska rainfall plot 056 and the six-year, 15-OFE Oregon hillslope. Each lane covered 36,530 OFE-days. Each constituent passed the unchanged daily and period budget checker. [Deck definitions and reproduction](../../shared-solver-regression.md)

| Measure | U1 versus revision 3 | U2 versus revision 3 |
| --- | --- | --- |
| Physics, seven files per case | All 35 identical | All 35 identical |
| Daily ledger records changed, N / P / pesticide | 0 / 0 / 0 | 36,530 / 31,620 / 0 |
| Largest absolute period N residual across cases | 0.005851 kg/ha in both | Fell from 0.005851 to 0.00005217 kg/ha |
| First-day opening P inventory | Identical in every OFE | Identical in every OFE |
| Largest P stock and runoff differences on an OFE-day | Both zero | 0.0000009415 and 0.000000007451 kg/ha |

The first P stock difference occurred on April 9, 2020 in Oregon and October 28 of year 2 in the Grand Lake legume. The P equations use total organic N in the denominator of active organic P mineralization. In a paired Colorado control, reducing the humus mineralization coefficient (CMN) from 0.0003 to 0.0000000003 preserved all 1,095 P ledger rows byte for byte while every N row still differed between binaries. Using the native estimate of initial organic P from stable organic N also passed both revisions. This deck's first-day opening P matched across binaries. The ordinary P changes are consistent with the existing N-dependent mineralization. The five decks supported combining U1 and U2 for wider testing.

U1 preserved the ordinary gas flux bit for bit in every ledger row. Independent inspection of the coupled boundary driver verified that the gas ledger hook captures the flux *after* capping it by available ammonium. Its two near-threshold positive cases produced gaseous N losses of 9.894e-10 and 5.838e-9 kg/ha, quantitatively consistent with the separate analytical calculation. The release's isolated mechanism and field acceptance tests govern the singular case. [Native ablation and frozen gates](https://github.com/wepp-in-the-woods/wepp-forest/tree/0a64ced7f/docs/ablation/20261206_fractious-injustice_p138_wq_nitrogen)

## Separate synthetic zero-CMN boundary

Setting CMN to **exactly zero** in the Colorado legume deck exposed an inherited residue C:N division on April 19 of model year 1. The released revision 3 and U2 executables both trapped at `computeNutrientMineralization.f90:120`. The second soil layer had no residue, fresh organic N or nitrate. The single-precision division attempted 0/0. This synthetic diagnostic is additional to the 27 frozen sentinels. Its input SHA-256 (sorted filename and content digest pairs) is `44f3557d4531bbde8213f6759d2702586bf881b4c3081f896dfe864bf5ea6f8b`. Results from the incomplete run are excluded from numerical comparisons.

The replayer stages the legume deck, changes one coefficient and checks the native process signal and source location. Supply the historical fixture checkout at `c20180723`, the executable and a fresh directory. [Zero-CMN reproducer](reproduce_zero_cmn.py)

```bash
python3 reproduce_zero_cmn.py /path/to/forest-fixture-checkout /path/to/wepp_hill /tmp/zero-cmn-case
```

The released revision 3 binary SHA-256 was `5aaf5c34f9f96448a62e13b5072e1d380455108e1ef5257c54d426546e2108ad`. U1 used `a015347ea30b80ebee4792fc1d38805f55a75c8e75799205cb2d843238ec896c`, U2 used `35fb9fe24677a38497c463b28eaa29e78a72ecdaad6227f472dc3d6bef721a74`.
