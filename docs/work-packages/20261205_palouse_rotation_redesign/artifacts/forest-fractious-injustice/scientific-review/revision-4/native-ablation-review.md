# Independent review of the nitrogen solver changes

This precombination review covers the two proposed solver corrections on prepared Forest inputs. The acceptance criteria and the failing hillslope input manifest were frozen on Forest commit `0a64ced7f`. The unchanged reference is beta 5 revision 3. The independent review approved both individual changes for testing together.

| Native lane | Independent scientific disposition |
| --- | --- |
| Released baseline and observed baseline (L00/O1) | Both reproduced the May 4, 2009 floating-point exception on treatment 212, hillslope 138. The debugger identified OFE 1, layer 1. The observed run also retained the final pre-chemistry marker on day 124. |
| Skip the singular transfer (G1) | Rejected. It completed the full incident deck, but lost a resolvable transfer on a separate control. The stable organic N budget failures persisted. |
| Singular reaction partition only (U1, `e8bace8c`) | Accepted for combination. The incident completes all 39 years and both nutrient budgets pass. On a control with initial ammonium of 1 kg/ha, U1 delivered 2.737045 × 10⁻⁸ kg/ha as nitrate and 5.838300 × 10⁻⁹ kg/ha as gas. G1 delivered zero. Both positive pathways also remained observable at the incident threshold, where the debit was smaller than the ammonium stock's precision. A dry signed-cancellation control now reports an invalid negative rate with OFE/layer context. |
| Stable organic nitrogen precision only (U2, `0bef60ee`) | Accepted for combination. On the base project's largest revision 3 absolute N residual, hillslope 52, the 39-year imbalance fell from −1.522196 to −0.001264 kg N/ha. Initial P inventory stayed at 32,598.362831 kg P/ha, and the unchanged P budget passed under both binaries. |

## Crop growth and water response

With all stress responses active, hill 52 produced one different harvest out of 39. Its 2007 wheat yield rose by 0.001 kg/m² (10 kg/ha at printed precision). The water and element files had changes on 2,303 and 528 lines respectively. A diagnostic pair set only the nitrogen factor in Forest's `grow.for` minimum to one in both revisions. Water, temperature and phosphorus stress remained active. The two diagnostic runs then produced identical water files, element files and harvest records over all 39 years. The daily chemistry files still differed. This isolates the physical response to the model's existing nitrogen–crop growth feedback. [Hill 52 receipts](growth-stress-control.json)

On hillslope 138, an independent Forest comparison injected only the U2 nitrogen-stress trace into U1 at the same growth boundary. It recovered all seven U2 physical file hashes. Swapping phosphorus stress alone preserved all seven U1 hashes. The traces differed on 2,049 dates for N and zero dates for P. The first different N stress occurred on day 120 of 1989. This explains why U2 avoided the incident date on that one trajectory. The singular U1 repair remains necessary on its own terms. [Forest incident and frozen case](https://github.com/wepp-in-the-woods/wepp-forest/tree/0a64ced7f/docs/ablation/20261206_fractious-injustice_p138_wq_nitrogen)

These are independent lane controls. The combination needs to qualify on the same frozen inputs, outside-region controls and the production project before its scenario report can be interpreted. [Non-Palouse controls](../non-palouse-nitrogen-ablation.md)
