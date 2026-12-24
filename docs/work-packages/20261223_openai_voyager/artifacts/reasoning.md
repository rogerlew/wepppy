# Measuring individual and joint reasoning

**The question.** Does this investigator solve harder scientific problems with an agent than either could solve separately? Can another investigator reproduce that advantage? Treat both as empirical questions. No participant has been tested for this proposal.

## Two different measurements

| Requested estimate | Appropriate measure | Current result |
| --- | --- | --- |
| Individual IQ | If desired privately, an appropriately qualified examiner can administer an individually normed instrument such as [WAIS-5](https://www.pearsonassessments.com/en-us/Store/Professional-Assessments/Cognition-%26-Neuro/Wechsler-Adult-Intelligence-Scale-%7C-Fifth-Edition/p/P100071002) under its standard conditions. Record instrument, date, applicable norms, composite, confidence interval and any limitation on interpretation. | Unmeasured. No personal testing is needed for this application. |
| Combined human–agent IQ | A human IQ norm cannot be applied to a team using an external reasoning system. Estimate task-specific joint performance, the gain over the unaided person and the gain over the stronger solo participant. | No validated IQ conversion or observed team score in this record. |

The [Standards for Educational and Psychological Testing](https://www.testingstandards.net/uploads/7/6/6/4/76643089/9780935302356.pdf#page=22) require evidence for the intended interpretation of a score. Project history and application scores do not establish either estimate. Keep personal test materials and results outside the public project. The distinction between improvement over humans and improvement over the best individual performer follows [Vaccaro, Almaatouq and Malone](https://pubmed.ncbi.nlm.nih.gov/39468277/).

## Proposed follow-up after the pilot

The six-week pilot compares agent arms and measures human handoff. It has no unaided investigator arm. The following study requires a separate budget, consent and the applicable institutional review determination before recruiting or collecting participant data.

Prepare 24 fresh, difficulty-matched triplets, six per task family, balanced between faulty and clean cases. Each set tests the same principle with three distinct implementations. Exclude cases prepared by the participant. Randomly allocate one variant in each set to the investigator alone (H), the frozen agent alone (A), and the investigator with that same agent (T). Randomize which of H and T comes first, interleave families, separate related tasks across sessions and withhold scores and solutions. Test for order effects. Provide the same offline references, code execution and 45-minute wall limit. Only A and T receive model access with equal inference ceilings. Record human effort and machine cost separately.

For each variant award one point each for a correct decision, an independently runnable discriminating test, a correct mechanism with a numerical prediction, and a repair that transfers or justified preservation of a clean implementation. Wrong final decisions score zero. Mask condition labels for two scorers. Report agreement, adjudicate discrepancies and count missing trials as zero. Publish distributions and paired differences by triplet.

- **Unaided and combined capability.** H, A and T are each the points earned divided by 96, expressed as percentages. Also report correct difficult cases and unjustified edits on clean cases separately.
- **Augmentation.** T − H, in percentage points, estimates how much assistance changed the human's score.
- **Complementarity.** T − max(H, A) asks whether collaboration exceeded the stronger solo average. A negative result is important. For illustration only, H = 60%, A = 80% and T = 75% means +15 points of augmentation and −5 points of complementarity.
- **Judgment.** Record confidence before outcomes. Report mean squared error between estimated probability and actual correctness, correction of wrong advice, abandonment of correct answers and review minutes per verified resolution. Give denominators. A zero-resolution arm has undefined minutes per resolution.
- **Transfer.** Repeat with other operators and a substitute model on unseen cases before claiming generality. Report sensitivity to case mix, order, inference budget and operator experience. Bootstrap complete triplets within family for descriptive intervals.

Budget the extension separately. Seventy-two attempts at 45 minutes require at most 54 elapsed task-hours, 36 participant-hours and 48 model-assisted runs before preparation and scoring. A single investigator's result describes one pairing and these tasks. Estimating a population percentile would require an independent, representative calibration sample and evidence that the tasks behave comparably across conditions.
