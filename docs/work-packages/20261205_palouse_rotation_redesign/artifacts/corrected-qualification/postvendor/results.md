# Palouse Agriculture study after vendoring WEPP-WQ beta 5 revision 3

This revision 3 study is the retained baseline for the subsequent revision 4 qualification. [Revision 4 treatment results and budget comparison](../beta5-revision4/results.md)

The study uses the hillslope and watershed executables from the WEPPpy checkout. It repeats the 30-year production runs for eight Pullman fallow and fertilizer treatments and 36 regional tillage treatments, plus one independent duplicate. Climate, soil, management, nutrient inputs and the WEPP queue follow the same preparation path as the preceding candidate study. [Reproduction instructions](../reproduce.md) · [Candidate study](../beta5-revision3/results.md)

## Crop rotations and fertilizer

At Pullman on soil map unit 68563, all eight treatments passed daily and 30-year mass balance for both nitrogen and phosphorus. Each Reduced program delivered half of its paired Reference cereal nitrogen at the same modeled dates and placements. All eight native nutrient ledgers matched the earlier candidate byte for byte. The two-fallow programs each produced six harvested lentil crops with positive nitrogen fixation and harvested nitrogen and phosphorus. [Program budgets and native ledger hashes](qualification.json) · [Annual crops, applications and harvests](../frequency-annual.csv) · [Winter crop residue samples](../frequency-state.csv)

| Fallow years per ten | Harvests in 30 years, each program | Reference N over 30 years (kg/ha) | Reduced N over 30 years (kg/ha) |
| ---: | ---: | ---: | ---: |
| 0 | 30 | 1,513.15 | 756.57 |
| 2 | 24 | 1,203.79 | 601.90 |
| 3 | 21 | 1,462.71 | 731.36 |
| 5 | 15 | 1,092.83 | 546.41 |

## Regional tillage response

In every one of the 12 station–soil combinations the 27-year mean delivered runoff and sediment increased from no-till to mulch till to conventional till. Each treatment used its catalog management and production conductivity. The first three years were warm-up. The ordering can reverse for an individual year, as shown by the 324 annual comparisons below. These modeled responses test treatment direction on a fixed hillslope. [Case means](../regional/cases.csv) · [Annual comparisons by station, soil and crop](../regional/comparisons.csv)

| Outcome | Strictly increasing | Ordered with ties | Reversals |
| --- | ---: | ---: | ---: |
| Annual delivered runoff | 301 | 12 | 11 |
| Annual delivered sediment | 100 | 198 | 26 |

Every regional case passed daily checks for N and P, and all 36 passed the cumulative P budget. **Twenty of 36 exceeded the cumulative N tolerance.** Each 30-year residual reproduced the earlier regional review to within 10⁻¹² kg/ha. For nitrogen accounting, use only the station–soil–treatment combinations that passed. [Case-level daily and period budgets](regional-budgets.csv) · [Regional nutrient review](../../regional-chemistry-review/review.md)

## Executed files and queue readback

On December 6, 2026 (UTC), the first WEPP queue job started at 01:59:38 and the last project finished at 02:12:17. All 135 hillslope executable traces and all 45 watershed executable traces matched the corresponding Git-tracked binary. The worker read these files directly from the checkout at `15ed4fff0`, which includes vendor commit `4d5eadc7f`. For all 45 runs, daily chemistry on the selected hillslope, two watershed reports, and water and element output on each of the three hillslopes matched the candidate byte for byte (405 comparisons). The regular regional collector also accepted the separately submitted duplicate. [Every project, job, UTC timestamp and executed digest](jobs.csv) · [Readback verifier](verify_run_readback.py)

The six frequency and regional result tables reproduced the candidate study byte for byte. The Forest operator archive at `/workdir/palouse-tillage-qualification/` retains all 45 complete projects and all 44 distinct treated-hillslope nutrient ledgers, the native checker, final reports and queue logs. Two SHA-256 values identify the archives. Verification finished at 02:14:21 UTC. [Archive identities and input provenance](qualification.json)
