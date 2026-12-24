# Can an AI agent discover the test a watershed model is missing?

**Public research proposal for [OpenAI Voyager](https://openai.com/index/voyager/)** · Roger Lew, University of Idaho · December 2026 · Discussion draft

**Preparation closed 2026-12-24 UTC** · [Public proposal PR #883](https://github.com/rogerlew/wepppy/pull/883). The reviewed form answer, study design, evidence and reproducible checks are ready. No application has been submitted. The rehearsal and any full study require a separate decision.

Which burned slopes should a city treat first to protect drinking water? Two models could agree on total sediment and still send a crew to the wrong place if both assign it to the wrong tributary.

We have seen a related failure. In the [Grand Lake comparison](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/46a71e61447d2da7e3290ef2eb051d0a99aeaf71/docs/work-packages/20261216_grand_lake_balance/package.md#L33-L198), two channel solvers agreed on every daily water balance under identical inputs. Both introduced about 279 cubic meters of excess water on day one. The **annual peak was unchanged** after correction. That result involved a synthetic storm. It proves nothing about a city's past decisions.

A simple water budget detects that error. We want to learn whether a frontier agent can **design an experiment that exposes a shared fault surviving even local checks**, repair it and leave enough evidence for a second scientist to challenge the result.

## A two-case invitation

Give an OpenAI evaluator and the investigator two practice bundles. Time the work needed to build an independent physical reference. If the rehearsal succeeds, compare fixed diagnostics, an expert using those diagnostics, current Codex and a Voyager model across 12 new faults and 12 clean controls. Give the cheaper methods every chance to win.

The proposed six-week ceiling is 51 million metered model tokens across both model arms, 554 CPU-hours and 232.75 person-hours. Independent staffing and access are open dependencies. No blind outcomes or partnership are claimed. The [study](artifacts/study.md) specifies the stop conditions and what would warrant expansion.

## Read or reproduce

| Question | Evidence |
| --- | --- |
| What would go in the registration? | [Plain-text answer](artifacts/answer.txt) · [Program research and resource request](artifacts/voyager.md) |
| What is already working? | [Technical history, failed approaches and next steps](artifacts/record.md) · [Source and activity measurements](artifacts/scale.md) |
| How strong is the platform claim? | [Comparison with six alternatives](artifacts/comparison.md) |
| Can a second person check the work? | [Trial protocol](artifacts/study.md) · [Individual and joint reasoning](artifacts/reasoning.md) |
| What informs the research? | [OSSI charter and companion drafts](https://github.com/rogerlew/wepppy/pull/882) · [University of Idaho mission](https://www.uidaho.edu/policies/fsh/1/1320) |
| How was this proposal challenged? | [Rubric](artifacts/rubric.md) · [Revision record](notes/review.md) · [GPT-6.3 Astra perspective](notes/astra-perspective.md) |

From this package's **artifacts** directory with Python 3.11 or later, run the following.

```sh
python3 -B check.py
python3 -B check.py --public
```

The first command uses no network. It independently predicts the Grand Lake residual from published inflows, demonstrates a release of stored water and a hidden source swap, checks form length and reconciles the tables. The second also checks the [source index](artifacts/sources.csv) against fixed public revisions. A marker match establishes that text is present. Read the linked lines to judge the claim. The original Fortran replay requires separately available source. The proposals, study design, checker and demonstrations are open for criticism.

## Scope and responsibility

Roger Lew directed the preparation. Codex assisted with research, drafting, measurements, scripts and review. Three separate model contexts assessed the text. Readers should examine the evidence independently. This package concerns the design of a study. It changes no model, user permission, service or documentation navigation. Security impact is **none** for the deployed system. No dedicated runtime security review applies. The public files passed a separate disclosure check. The [tracker](tracker.md) records verification, open questions and the [execution plan](prompts/completed/application.md).
