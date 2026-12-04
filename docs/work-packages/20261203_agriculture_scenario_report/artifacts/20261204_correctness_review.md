# Agriculture report correctness and UX review

Implementation revisions `24a6298b1` and `d6be0f0db`, reviewed 2026-12-04 UTC against the [report contract](../../../schemas/agriculture-scenario-report.md). Independent reviewer wq_correctness identified the following cases. The implementation team repaired each and retained regressions.

| Finding | Resolution and evidence |
| --- | --- |
| A missing intersection hid completed scenarios. | Determine availability from each target's own results. Preserve the reference and target rows, show a separate message for an empty match and preserve unrelated sections. |
| Unrelated land and years could disqualify wheat comparisons or label matching management as different. | Compute annual identity on matched applied-N observations and wheat eligibility on matched crop-phase occurrences. Regression fixtures include differing hillslope footprints and years. |
| An absent edge year removed otherwise identifiable crop phases. | Recover the executed simulation calendar from the run deck and climate, then limit the summary to complete observed phases. |
| A stale prepared schedule could look like executed expenditure. | Respect the producer's pending, empty and partial execution receipt before reading chemistry or fertilizer. Retain the established no-receipt behavior for legacy results. |
| The base limited a 221/222 comparison to an unchanged hillslope in the qualification project. | Readers can select completed children together and use either as the reference. Annual costs, coverage and thresholds update on the selected land. |
| Rejected price, stored zero, unit changes and print. | A project-owner Chromium session saved zero through the report on a private writable copy made public for the second-session check. A fresh anonymous session and an editor reload both read zero, and disk held 0.0. Both children's controller, manifests, physical management and dated fertilizer schedule remained byte-identical to their sources. The frontend fixture checked recovery, preserved canonical price through unit changes, and printed the price and reference used. |

## Observed Forest comparison

Chromium opened the candidate WEPPcloud report using the public Forest project data on a read-only mount with separate log scratch. Its seven targets covered 144 matched hillslopes, 764.010 ha and 39 calendar years (1986–2024). The report read all six nutrient measures in a single projected scan per target. Initial browser rendering took 29.1 seconds during qualification, with 10,173 bytes of embedded report data. Reference and price changes reuse that summary. File sources were each target's own `landuse/landuse.parquet`, `wepp/runs/` and `wepp/output/interchange/`. The [public source project](https://forest.tail305ec9.ts.net/weppcloud/runs/fractious-injustice/palouse-agriculture/) remains the operator reference.

| Base annual value | Verified result |
| --- | ---: |
| Applied fertilizer N | 46.70213 kg N/ha |
| Surface runoff | 26.21117 mm |
| Sediment leaving the hillslope | 174.86139 kg/ha |
| Runoff, sediment and bottom-profile N | 0.152895, 0.451064 and 0.109071 kg N/ha |
| Runoff, sediment and bottom-profile P | 0.042728, 0.454480 and 0 kg P/ha |

Independent reads from annual physical rows and the surface daily Parquet produced 26.2111682 mm runoff, 174.8613943 kg/ha sediment, and 0.1528947950 kg N/ha in surface runoff. The browser showed 0.1529 kg N/ha/year. Both native p1 and p2 deepest layers had 366 dates in 2024. Their nitrate losses were 0.029 and 0.030 kg N/ha over 9.361881 and 12.866906 ha, yielding 0.02957884 kg N/ha over the two unequal areas.

The independent 221/222 qualification pair included one hillslope retaining Reference N in both scenarios. Selecting both children in Chromium gave 15.029 ha of shared cropland and a break-even of 1.47 bu/treated acre across that mixed area at $7/bu. On the changed hillslope alone, the executed inputs reproduced the approved example of $53.55/treated wheat acre, $26.78/acre/year over the rotation and 7.65 bu/treated acre. Reversing the reference preserved the higher-rate treatment and positive threshold. The [browser smoke](../../../../wepppy/weppcloud/static-src/tests/smoke/agriculture-scenario-report.spec.js) exercises child selection and print.

On a disposable base-only project the normal run page returned 200 and contained exactly one report link outside the disabled scenario-editing controls. Following it returned 200 and only the base target.

The 357 focused backend, route, NoDb and template tests passed (WCTL receipt `22d22039cf0e4a95babb8e91a309ffce`). Frontend lint, 129 Jest suites (1,129 tests), nine Node tests, the Chromium two-child smoke, NoDb version stubtest, test-stub hygiene and changed-file broad exception enforcement passed.

The full-suite malformed-request route matrix found a controller lookup before JSON decoding. The repair preserves project authorization, rejects malformed JSON before project hydration, and passed the full WEPPcloud replay. See the [tracker](../tracker.md#final-regression-results) for the two test receipts.

Implementation is validated locally against actual Forest inputs and outputs. Deployment is a separate operation.
